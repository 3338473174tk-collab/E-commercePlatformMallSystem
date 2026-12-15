"""后台角色与权限管理 API。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.dependencies import DBSession, require_permission
from app.models import Permission, Role
from app.schemas.common import success

router = APIRouter(prefix="", dependencies=[Depends(require_permission("role:manage"))])


class RolePermRequest(BaseModel):
    permission_ids: list[int]


@router.get("/roles")
def list_roles(db: DBSession):
    roles = db.query(Role).all()
    return success([{
        "id": r.id, "name": r.name, "code": r.code, "description": r.description,
        "status": r.status,
        "permissions": [{"id": p.id, "code": p.code, "name": p.name} for p in r.permissions],
    } for r in roles])


@router.put("/roles/{role_id}/permissions")
def update_role_permissions(role_id: int, req: RolePermRequest, db: DBSession):
    role = db.query(Role).filter(Role.id == role_id).first()
    if role is None:
        raise BizException(ErrorCode.NOT_FOUND, "角色不存在")
    perms = db.query(Permission).filter(Permission.id.in_(req.permission_ids)).all()
    role.permissions = perms
    db.commit()
    return success(message="权限已更新")


@router.get("/permissions")
def list_permissions(db: DBSession):
    perms = db.query(Permission).all()
    return success([{
        "id": p.id, "name": p.name, "code": p.code, "type": p.type,
    } for p in perms])
