"""分类 API 路由（公开）。"""
from __future__ import annotations

from fastapi import APIRouter

from app.dependencies import DBSession
from app.schemas.common import success
from app.services.category_service import CategoryService

router = APIRouter(prefix="/categories", tags=["分类"])


@router.get("")
def list_categories(db: DBSession):
    """获取分类树（仅启用）。"""
    svc = CategoryService(db)
    tree = svc.list_tree(include_disabled=False)
    return success([c.model_dump() for c in tree])
