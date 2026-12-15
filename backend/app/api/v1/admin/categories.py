"""后台分类管理 API。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import DBSession, require_permission
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.schemas.common import success
from app.services.category_service import CategoryService

router = APIRouter(prefix="/categories", dependencies=[Depends(require_permission("category:manage"))])


@router.get("")
def list_categories(db: DBSession):
    svc = CategoryService(db)
    return success([c.model_dump() for c in svc.list_tree(include_disabled=True)])


@router.post("")
def create_category(req: CategoryCreate, db: DBSession):
    svc = CategoryService(db)
    return success(svc.create(req).model_dump(), "分类创建成功")


@router.put("/{category_id}")
def update_category(category_id: int, req: CategoryUpdate, db: DBSession):
    svc = CategoryService(db)
    return success(svc.update(category_id, req).model_dump(), "分类已更新")


@router.delete("/{category_id}")
def delete_category(category_id: int, db: DBSession):
    svc = CategoryService(db)
    svc.delete(category_id)
    return success(message="分类已删除")
