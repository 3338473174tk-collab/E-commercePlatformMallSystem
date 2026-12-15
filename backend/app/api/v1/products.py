"""商品 API 路由（公开）。"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.dependencies import DBSession
from app.schemas.common import success
from app.schemas.product import ProductQuery
from app.services.product_service import ProductService

router = APIRouter(prefix="/products", tags=["商品"])


@router.get("")
def list_products(
    db: DBSession,
    category_id: int | None = None,
    brand: str | None = None,
    keyword: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    in_stock: bool | None = None,
    sort: str = Query(default="default"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
):
    """商品列表（筛选、排序、分页）。"""
    q = ProductQuery(
        category_id=category_id, brand=brand, keyword=keyword,
        min_price=min_price, max_price=max_price, in_stock=in_stock,
        sort=sort, page=page, page_size=page_size,
    )
    svc = ProductService(db)
    return success(svc.list_products(q))


@router.get("/{product_id}")
def product_detail(product_id: int, db: DBSession):
    """商品详情。"""
    svc = ProductService(db)
    detail = svc.get_detail(product_id)
    return success(detail.model_dump())
