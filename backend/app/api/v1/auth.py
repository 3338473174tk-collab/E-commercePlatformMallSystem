"""认证 API 路由。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, DBSession
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    UpdateProfileRequest,
    UserInfo,
)
from app.schemas.common import success
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register")
def register(req: RegisterRequest, db: DBSession):
    """用户注册。"""
    svc = AuthService(db)
    user = svc.register(req)
    return success(user.model_dump(), "注册成功")


@router.post("/login")
def login(req: LoginRequest, db: DBSession):
    """用户登录，返回 JWT。"""
    svc = AuthService(db)
    token = svc.login(req)
    return success(token.model_dump(), "登录成功")


@router.post("/logout")
def logout():
    """登出（前端清除 Token 即可）。"""
    return success(message="已退出登录")


@router.get("/me")
def me(current_user: CurrentUser, db: DBSession):
    """获取当前登录用户信息。"""
    svc = AuthService(db)
    return success(svc.get_current_user_info(current_user).model_dump())


@router.put("/profile")
def update_profile(req: UpdateProfileRequest, current_user: CurrentUser, db: DBSession):
    """修改个人资料（用户名/邮箱/手机号/头像）。"""
    svc = AuthService(db)
    return success(svc.update_profile(current_user, req).model_dump(), "资料已更新")


@router.post("/change-password")
def change_password(req: ChangePasswordRequest, current_user: CurrentUser, db: DBSession):
    """修改密码。"""
    svc = AuthService(db)
    svc.change_password(current_user, req)
    return success(message="密码修改成功")
