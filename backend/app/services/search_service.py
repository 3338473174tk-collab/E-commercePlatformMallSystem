"""搜索服务：Elasticsearch 优先，不可用时降级为 SQL 模糊搜索。"""
from __future__ import annotations

import logging

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.elasticsearch import PRODUCT_INDEX, get_es, is_es_available
from app.core.redis import get_cache
from app.models import Product, ProductSku
from app.schemas.common import page_result

logger = logging.getLogger(__name__)


class SearchService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def search(
        self,
        keyword: str,
        page: int = 1,
        page_size: int = 10,
        sort: str = "default",
    ) -> dict:
        """商品搜索。"""
        if is_es_available():
            return self._search_es(keyword, page, page_size, sort)
        return self._search_sql(keyword, page, page_size, sort)

    def _search_es(self, keyword: str, page: int, page_size: int, sort: str) -> dict:
        """ES 搜索，带高亮。"""
        es = get_es()
        if es is None:
            return self._search_sql(keyword, page, page_size, sort)
        from_idx = (page - 1) * page_size
        body: dict = {
            "query": {
                "multi_match": {
                    "query": keyword,
                    "fields": ["name^3", "brand^2", "category_name", "description"],
                    "type": "best_fields",
                    "fuzziness": "AUTO",
                }
            },
            "highlight": {
                "fields": {"name": {}, "description": {}},
                "pre_tags": ["<em>"],
                "post_tags": ["</em>"],
            },
            "from": from_idx,
            "size": page_size,
        }
        if sort == "sales":
            body["sort"] = [{"sales": {"order": "desc"}}]
        elif sort == "price_asc":
            body["sort"] = [{"price": {"order": "asc"}}]
        elif sort == "price_desc":
            body["sort"] = [{"price": {"order": "desc"}}]
        try:
            resp = es.search(index=PRODUCT_INDEX, body=body)
            hits = resp.get("hits", {}).get("hits", [])
            total = resp.get("hits", {}).get("total", {}).get("value", 0)
            items = []
            for h in hits:
                src = h["_source"]
                highlight = h.get("highlight", {})
                items.append({
                    "id": src["id"],
                    "name": highlight.get("name", [src["name"]])[0],
                    "brand": src.get("brand"),
                    "price": src.get("price"),
                    "sales": src.get("sales"),
                    "main_image": src.get("main_image"),
                })
            return page_result(items, total, page, page_size)
        except Exception as exc:  # noqa: BLE001
            logger.warning("ES 搜索失败，降级 SQL: %s", exc)
            return self._search_sql(keyword, page, page_size, sort)

    def _search_sql(self, keyword: str, page: int, page_size: int, sort: str) -> dict:
        """SQL 模糊搜索降级。"""
        like = f"%{keyword}%"
        query = self.db.query(Product).filter(
            Product.status == 1,
            or_(Product.name.like(like), Product.subtitle.like(like), Product.brand.like(like)),
        )
        if sort == "sales":
            query = query.order_by(Product.sales.desc())
        elif sort == "newest":
            query = query.order_by(Product.created_at.desc())
        else:
            query = query.order_by(Product.sort.asc(), Product.id.desc())
        total = query.count()
        offset = (page - 1) * page_size
        products = query.offset(offset).limit(page_size).all()
        items = []
        for p in products:
            skus = self.db.query(ProductSku).filter(ProductSku.product_id == p.id).all()
            prices = [s.price for s in skus]
            items.append({
                "id": p.id,
                "name": p.name,
                "brand": p.brand,
                "price": min(prices) if prices else None,
                "sales": p.sales,
                "main_image": p.main_image,
            })
        return page_result(items, total, page, page_size)

    def sync_product(self, product: Product) -> None:
        """同步单个商品到 ES。"""
        es = get_es()
        if es is None:
            return
        try:
            skus = self.db.query(ProductSku).filter(ProductSku.product_id == product.id).all()
            prices = [s.price for s in skus]
            doc = {
                "id": product.id,
                "name": product.name,
                "subtitle": product.subtitle or "",
                "description": product.description or "",
                "brand": product.brand or "",
                "category_id": product.category_id,
                "price": min(prices) if prices else 0,
                "sales": product.sales,
                "stock": sum(s.stock for s in skus),
                "rating": product.rating,
                "status": "online" if product.status == 1 else "offline",
                "created_at": product.created_at.isoformat() if product.created_at else None,
            }
            es.index(index=PRODUCT_INDEX, id=product.id, document=doc)
        except Exception as exc:  # noqa: BLE001
            logger.warning("同步商品到 ES 失败: %s", exc)

    def delete_product(self, product_id: int) -> None:
        """从 ES 删除商品。"""
        es = get_es()
        if es is None:
            return
        try:
            es.delete(index=PRODUCT_INDEX, id=product_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning("从 ES 删除商品失败: %s", exc)

    def reindex_all(self) -> int:
        """全量重建索引，返回同步数量。"""
        es = get_es()
        if es is None:
            return 0
        try:
            # 删除旧索引重建
            if es.indices.exists(index=PRODUCT_INDEX):
                es.indices.delete(index=PRODUCT_INDEX)
            from app.core.elasticsearch import PRODUCT_INDEX_MAPPING
            es.indices.create(index=PRODUCT_INDEX, body=PRODUCT_INDEX_MAPPING)
            products = self.db.query(Product).all()
            for p in products:
                self.sync_product(p)
            return len(products)
        except Exception as exc:  # noqa: BLE001
            logger.warning("全量重建索引失败: %s", exc)
            return 0
