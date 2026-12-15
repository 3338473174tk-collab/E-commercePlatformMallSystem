"""后台操作日志 API。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import String, cast

from app.dependencies import DBSession, require_permission
from app.models import OperationLog, User
from app.schemas.common import page_result, success

router = APIRouter(prefix="/logs", dependencies=[Depends(require_permission("log:view"))])


@router.get("")
def list_logs(db: DBSession,
              module: str | None = None,
              keyword: str | None = None,
              page: int = Query(default=1, ge=1),
              page_size: int = Query(default=20, ge=1, le=100)):
    query = db.query(OperationLog, User.username).outerjoin(
        User, User.id == OperationLog.user_id
    )
    if module:
        query = query.filter(OperationLog.module == module)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            cast(User.username, String).like(like)
            | OperationLog.module.like(like)
            | OperationLog.action.like(like)
            | OperationLog.description.like(like)
        )
    total = query.count()
    rows = query.order_by(OperationLog.id.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()
    items = [{
        "id": log.id,
        "user_id": log.user_id,
        "username": username or "系统",
        "module": log.module,
        "action": log.action,
        "target": log.target,
        "description": log.description,
        "method": log.method,
        "path": log.path,
        "ip": log.ip,
        "result": log.result,
        "request_data": log.request_data,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    } for log, username in rows]
    return success(page_result(items, total, page, page_size))
