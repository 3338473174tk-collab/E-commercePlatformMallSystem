"""搜索 API 路由。"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.dependencies import DBSession
from app.schemas.common import success
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["搜索"])


@router.get("")
def search_products(
    db: DBSession,
    keyword: str = Query(..., description="搜索关键词"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    sort: str = Query(default="default", description="default|sales|price_asc|price_desc|newest"),
):
    """商品搜索（ES 优先，失败降级 SQL）。"""
    svc = SearchService(db)
    return success(svc.search(keyword, page, page_size, sort))
