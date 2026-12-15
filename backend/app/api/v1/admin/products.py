"""后台商品管理 API。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.dependencies import DBSession, require_permission
from app.schemas.common import success
from app.schemas.product import ProductCreate, ProductUpdate, SkuCreate, SkuUpdate
from app.services.product_service import ProductService
from app.services.search_service import SearchService

router = APIRouter(prefix="/products", dependencies=[Depends(require_permission("product:view"))])


@router.get("")
def list_products(db: DBSession, keyword: str | None = None,
                  category_id: int | None = None,
                  page: int = Query(default=1, ge=1),
                  page_size: int = Query(default=10, ge=1, le=100)):
    from sqlalchemy import or_
    from app.models import Category, Product, ProductSku
    query = db.query(Product)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(or_(Product.name.like(like), Product.brand.like(like)))
    if category_id:
        query = query.filter(Product.category_id == category_id)
    total = query.count()
    products = query.order_by(Product.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    # 批量补分类名
    cat_ids = {p.category_id for p in products}
    cat_map = {
        c.id: c.name
        for c in db.query(Category).filter(Category.id.in_(cat_ids)).all()
    } if cat_ids else {}

    svc = ProductService(db)
    items = []
    for p in products:
        row = svc._to_list_out(p)
        row["category_name"] = cat_map.get(p.category_id, "-")
        # 累计销量（所有 SKU 之和）
        skus = db.query(ProductSku).filter(ProductSku.product_id == p.id).all()
        row["sold_count"] = sum(s.sold_count for s in skus)
        items.append(row)
    from app.schemas.common import page_result
    return success(page_result(items, total, page, page_size))


@router.post("", dependencies=[Depends(require_permission("product:edit"))])
def create_product(req: ProductCreate, db: DBSession):
    svc = ProductService(db)
    product = svc.create(req)
    # 同步 ES
    from app.models import Product
    p = db.query(Product).filter(Product.id == product.id).first()
    if p:
        SearchService(db).sync_product(p)
    return success(product.model_dump(), "商品创建成功")


@router.put("/{product_id}", dependencies=[Depends(require_permission("product:edit"))])
def update_product(product_id: int, req: ProductUpdate, db: DBSession):
    svc = ProductService(db)
    product = svc.update(product_id, req)
    from app.models import Product
    p = db.query(Product).filter(Product.id == product_id).first()
    if p:
        SearchService(db).sync_product(p)
    return success(product.model_dump(), "商品已更新")


@router.delete("/{product_id}", dependencies=[Depends(require_permission("product:edit"))])
def delete_product(product_id: int, db: DBSession):
    svc = ProductService(db)
    svc.delete(product_id)
    SearchService(db).delete_product(product_id)
    return success(message="商品已删除")


@router.put("/{product_id}/status", dependencies=[Depends(require_permission("product:status"))])
def update_status(product_id: int, status: int, db: DBSession):
    svc = ProductService(db)
    svc.update_status(product_id, status)
    return success(message="状态已更新")


@router.post("/{product_id}/skus", dependencies=[Depends(require_permission("product:edit"))])
def add_sku(product_id: int, req: SkuCreate, db: DBSession):
    svc = ProductService(db)
    sku = svc.add_sku(product_id, req)
    return success(sku.model_dump(), "SKU 添加成功")


@router.get("/{product_id}/skus", dependencies=[Depends(require_permission("product:view"))])
def list_skus(product_id: int, db: DBSession):
    """查询商品的全部 SKU 列表（用于编辑表单回填）。"""
    svc = ProductService(db)
    skus = svc.list_skus(product_id)
    return success([s.model_dump() for s in skus])


@router.put("/skus/{sku_id}", dependencies=[Depends(require_permission("product:edit"))])
def update_sku(sku_id: int, req: SkuUpdate, db: DBSession):
    """更新单个 SKU（规格/价格/原价/库存等）。"""
    svc = ProductService(db)
    sku = svc.update_sku(sku_id, req)
    # 同步 ES 索引
    from app.models import Product
    p = db.query(Product).filter(Product.id == sku.product_id).first()
    if p:
        SearchService(db).sync_product(p)
    return success(sku.model_dump(), "SKU 已更新")


@router.delete("/skus/{sku_id}", dependencies=[Depends(require_permission("product:edit"))])
def delete_sku(sku_id: int, db: DBSession):
    """删除单个 SKU（保留至少 1 个 SKU）。"""
    svc = ProductService(db)
    svc.delete_sku(sku_id)
    return success(message="SKU 已删除")
