"""商品服务：列表、详情、CRUD、上下架。"""
from __future__ import annotations

import json

from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.models import Category, Product, ProductSku
from app.schemas.common import page_result
from app.schemas.product import (
    ProductCreate, ProductDetailOut, ProductListOut, ProductQuery, ProductUpdate,
    SkuCreate, SkuOut, SkuUpdate,
)


class ProductService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_products(self, q: ProductQuery) -> dict:
        """商品列表：筛选、排序、分页。"""
        query = self.db.query(Product).filter(Product.status == 1)
        if q.category_id:
            # 包含子分类
            child_ids = self._get_descendant_category_ids(q.category_id)
            query = query.filter(Product.category_id.in_(child_ids))
        if q.brand:
            query = query.filter(Product.brand == q.brand)
        if q.keyword:
            like = f"%{q.keyword}%"
            query = query.filter(or_(Product.name.like(like), Product.subtitle.like(like)))
        if q.min_price is not None or q.max_price is not None:
            sub = self.db.query(ProductSku.product_id)
            if q.min_price is not None:
                sub = sub.filter(ProductSku.price >= q.min_price)
            if q.max_price is not None:
                sub = sub.filter(ProductSku.price <= q.max_price)
            query = query.filter(Product.id.in_(sub))
        if q.in_stock is True:
            sub = self.db.query(ProductSku.product_id).filter(ProductSku.stock > 0)
            query = query.filter(Product.id.in_(sub))

        # 排序
        if q.sort == "sales":
            query = query.order_by(Product.sales.desc())
        elif q.sort == "price_asc":
            query = query.order_by(Product.id.asc())  # 价格排序需关联 SKU，简化处理
        elif q.sort == "price_desc":
            query = query.order_by(Product.id.desc())
        elif q.sort == "newest":
            query = query.order_by(Product.created_at.desc())
        else:
            query = query.order_by(Product.sort.asc(), Product.id.desc())

        total = query.count()
        offset = (q.page - 1) * q.page_size
        products = query.offset(offset).limit(q.page_size).all()

        items = []
        for p in products:
            items.append(self._to_list_out(p))
        return page_result(items, total, q.page, q.page_size)

    def _get_descendant_category_ids(self, category_id: int) -> list[int]:
        """获取分类及其所有子分类 ID。"""
        ids = [category_id]
        children = self.db.query(Category.id).filter(Category.parent_id == category_id).all()
        for (cid,) in children:
            ids.extend(self._get_descendant_category_ids(cid))
        return ids

    def get_detail(self, product_id: int) -> ProductDetailOut:
        """商品详情。"""
        product = (
            self.db.query(Product)
            .options(selectinload(Product.skus))
            .filter(Product.id == product_id)
            .first()
        )
        if product is None:
            raise BizException(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        return self._to_detail_out(product)

    def create(self, req: ProductCreate) -> ProductDetailOut:
        """创建商品（含 SKU）。"""
        product = Product(
            name=req.name, subtitle=req.subtitle, description=req.description,
            category_id=req.category_id, brand=req.brand, main_image=req.main_image,
            images=req.images, status=req.status, sort=req.sort,
        )
        self.db.add(product)
        self.db.flush()
        # 如果前端没传 SKU，自动建一个默认 SKU（让详情页不卡）
        skus_data = req.skus if req.skus else [
            SkuCreate(
                sku_code=f"SKU-{product.id:06d}",
                spec_json='{}',
                price=req.price or 0,
                original_price=req.original_price,
                stock=req.stock or 0,
            )
        ]
        for sku in skus_data:
            self.db.add(ProductSku(product_id=product.id, **sku.model_dump()))
        self.db.commit()
        self.db.refresh(product)
        return self._to_detail_out(product)

    def update(self, product_id: int, req: ProductUpdate) -> ProductDetailOut:
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if product is None:
            raise BizException(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        data = req.model_dump(exclude_unset=True)

        # SKU 级字段（价格/原价/库存）单独处理：同步到主 SKU（id 最小的 SKU）
        sku_fields = {"price", "original_price", "stock"}
        sku_data = {k: data.pop(k) for k in list(data) if k in sku_fields}
        if sku_data:
            main_sku = (
                self.db.query(ProductSku)
                .filter(ProductSku.product_id == product_id)
                .order_by(ProductSku.id.asc())
                .first()
            )
            if main_sku is not None:
                if "price" in sku_data and sku_data["price"] is not None:
                    main_sku.price = sku_data["price"]
                if "original_price" in sku_data:
                    main_sku.original_price = sku_data["original_price"]
                if "stock" in sku_data and sku_data["stock"] is not None:
                    # 后台直接调整库存，不得小于已锁定库存
                    main_sku.stock = max(int(sku_data["stock"]), main_sku.locked_stock)

        # 商品级字段正常更新
        for k, v in data.items():
            setattr(product, k, v)
        self.db.commit()
        self.db.refresh(product)
        return self._to_detail_out(product)

    def delete(self, product_id: int) -> None:
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if product is None:
            raise BizException(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        self.db.delete(product)
        self.db.commit()

    def update_status(self, product_id: int, status: int) -> None:
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if product is None:
            raise BizException(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        product.status = status
        self.db.commit()

    def add_sku(self, product_id: int, req: SkuCreate) -> SkuOut:
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if product is None:
            raise BizException(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        sku = ProductSku(product_id=product_id, **req.model_dump())
        self.db.add(sku)
        self.db.commit()
        self.db.refresh(sku)
        return SkuOut.model_validate(sku)

    def list_skus(self, product_id: int) -> list[SkuOut]:
        """查询商品的全部 SKU（按 id 升序）。"""
        skus = (
            self.db.query(ProductSku)
            .filter(ProductSku.product_id == product_id)
            .order_by(ProductSku.id.asc())
            .all()
        )
        return [SkuOut.model_validate(s) for s in skus]

    def update_sku(self, sku_id: int, req: SkuUpdate) -> SkuOut:
        """更新单个 SKU 的规格/价格/原价/库存。"""
        sku = self.db.query(ProductSku).filter(ProductSku.id == sku_id).first()
        if sku is None:
            raise BizException(ErrorCode.PRODUCT_NOT_FOUND, "SKU 不存在")
        data = req.model_dump(exclude_unset=True)
        for k, v in data.items():
            setattr(sku, k, v)
        self.db.commit()
        self.db.refresh(sku)
        return SkuOut.model_validate(sku)

    def delete_sku(self, sku_id: int) -> None:
        """删除单个 SKU（保留至少 1 个 SKU，避免商品无规格可购）。"""
        sku = self.db.query(ProductSku).filter(ProductSku.id == sku_id).first()
        if sku is None:
            raise BizException(ErrorCode.PRODUCT_NOT_FOUND, "SKU 不存在")
        # 防御：商品至少保留 1 个 SKU
        rest = self.db.query(ProductSku).filter(
            ProductSku.product_id == sku.product_id,
            ProductSku.id != sku_id,
        ).count()
        if rest == 0:
            raise BizException(ErrorCode.PARAM_ERROR, "商品至少需保留一个 SKU")
        self.db.delete(sku)
        self.db.commit()

    def _to_list_out(self, p: Product) -> dict:
        skus = self.db.query(ProductSku).filter(ProductSku.product_id == p.id).all()
        prices = [s.price for s in skus]
        min_price = min(prices) if prices else None
        max_orig = max((s.original_price or s.price for s in skus), default=None)
        total_stock = sum(s.stock for s in skus)
        return ProductListOut(
            id=p.id, name=p.name, subtitle=p.subtitle, brand=p.brand,
            category_id=p.category_id, main_image=p.main_image, status=p.status,
            sales=p.sales, rating=p.rating, price=min_price, original_price=max_orig,
            stock=total_stock,
        ).model_dump()

    def _to_detail_out(self, p: Product) -> ProductDetailOut:
        skus = p.skus if hasattr(p, "skus") else (
            self.db.query(ProductSku).filter(ProductSku.product_id == p.id).all()
        )
        prices = [s.price for s in skus]
        min_price = min(prices) if prices else None
        total_stock = sum(s.stock for s in skus)
        # 原价：取所有 SKU 中最大的原价（原价需大于现价才算有效）
        orig_prices = [s.original_price for s in skus if s.original_price and s.original_price > s.price]
        max_orig = max(orig_prices) if orig_prices else None

        # spec_json 解析成可展示的 spec_value（多个规格值用 " / " 拼接）
        def _build_spec_value(spec_json: str | None) -> str | None:
            if not spec_json:
                return None
            try:
                data = json.loads(spec_json)
                if isinstance(data, dict):
                    return " / ".join(str(v) for v in data.values() if v)
            except (json.JSONDecodeError, TypeError):
                pass
            return spec_json  # 解析失败时原样返回

        sku_outs = []
        for s in skus:
            out = SkuOut.model_validate(s)
            out.spec_value = _build_spec_value(s.spec_json)
            sku_outs.append(out)

        return ProductDetailOut(
            id=p.id, name=p.name, subtitle=p.subtitle, description=p.description,
            brand=p.brand, category_id=p.category_id, main_image=p.main_image,
            images=p.images, status=p.status, sales=p.sales, rating=p.rating,
            sort=p.sort, price=min_price, original_price=max_orig, stock=total_stock,
            skus=sku_outs,
            created_at=p.created_at,
        )
