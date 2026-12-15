"""FastAPI 依赖：数据库会话、当前用户、权限校验。"""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.core.security import decode_access_token
from app.models import Permission, Role, User

# Bearer Token 解析
bearer_scheme = HTTPBearer(auto_error=False)

DBSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DBSession,
) -> User:
    """获取当前登录用户，未登录或 Token 无效抛出 401。"""
    if credentials is None:
        raise BizException(ErrorCode.TOKEN_MISSING, "请先登录后再进行此操作")
    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise BizException(ErrorCode.TOKEN_INVALID, "无效的登录凭证")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise BizException(ErrorCode.USER_NOT_FOUND, "用户不存在")
    if user.status == 0:
        raise BizException(ErrorCode.USER_DISABLED, "账号已被禁用")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_user_optional(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DBSession,
) -> User | None:
    """可选获取当前用户（用于未登录也可访问的接口）。"""
    if credentials is None:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = payload.get("sub")
        if not user_id:
            return None
        user = db.query(User).filter(User.id == int(user_id)).first()
        if user and user.status == 1:
            return user
    except BizException:
        return None
    return None


def require_permission(permission_code: str):
    """权限校验依赖工厂：校验当前用户是否拥有指定权限码。

    用法:
        @router.get("/xxx", dependencies=[Depends(require_permission("product:edit"))])
    """

    def _check(user: CurrentUser, db: DBSession) -> User:
        # 超级管理员跳过校验
        role_codes = {r.code for r in user.roles}
        if "SUPER_ADMIN" in role_codes:
            return user
        # 查询用户所有权限码
        perm_codes = set()
        for role in user.roles:
            perm_codes.update(p.code for p in role.permissions)
        if permission_code not in perm_codes:
            raise BizException(ErrorCode.PERMISSION_DENIED, "没有操作权限")
        return user

    return _check


def get_client_ip(request: Request) -> str:
    """获取客户端真实 IP。"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
