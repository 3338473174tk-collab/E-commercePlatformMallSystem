"""后台用户管理 API。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.dependencies import DBSession, require_permission
from app.models import User
from app.schemas.common import page_result, success

router = APIRouter(prefix="/users", dependencies=[Depends(require_permission("user:view"))])


@router.get("")
def list_users(db: DBSession, keyword: str | None = None,
               page: int = Query(default=1, ge=1),
               page_size: int = Query(default=10, ge=1, le=100)):
    query = db.query(User)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(or_(User.username.like(like), User.phone.like(like), User.email.like(like)))
    total = query.count()
    users = query.offset((page - 1) * page_size).limit(page_size).all()
    items = [{
        "id": u.id, "username": u.username, "phone": u.phone, "email": u.email,
        "status": u.status,
        "roles": [{"code": r.code, "name": r.name} for r in u.roles],
        "created_at": u.created_at.isoformat() if u.created_at else None,
    } for u in users]
    return success(page_result(items, total, page, page_size))


@router.put("/{user_id}/status", dependencies=[Depends(require_permission("user:edit"))])
def toggle_user_status(user_id: int, status: int, db: DBSession):
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise BizException(ErrorCode.USER_NOT_FOUND, "用户不存在")
    user.status = status
    db.commit()
    return success(message="状态已更新")
