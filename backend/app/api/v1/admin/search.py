"""后台搜索重同步 API（独立路由，避免与评价路由冲突）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import DBSession, require_permission
from app.schemas.common import success
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", dependencies=[Depends(require_permission("product:edit"))])


@router.post("/reindex")
def reindex_search(db: DBSession):
    svc = SearchService(db)
    count = svc.reindex_all()
    return success({"count": count}, f"索引重建完成，同步 {count} 条")
