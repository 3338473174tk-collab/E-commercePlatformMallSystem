"""认证相关 Schema。"""
from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    """注册请求。"""

    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    phone: str = Field(..., description="手机号")
    email: EmailStr = Field(..., description="邮箱")
    password: str = Field(..., min_length=8, max_length=72, description="密码")
    confirm_password: str = Field(..., description="确认密码")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        if not re.match(r"^1[3-9]\d{9}$", v):
            raise ValueError("手机号格式不正确")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("密码必须包含字母和数字")
        return v

    @field_validator("confirm_password")
    @classmethod
    def validate_confirm(cls, v: str, info) -> str:  # type: ignore[no-untyped-def]
        password = info.data.get("password")
        if password and v != password:
            raise ValueError("两次密码输入不一致")
        return v


class LoginRequest(BaseModel):
    """登录请求（用户名或手机号 + 密码）。"""

    account: str = Field(..., description="用户名或手机号")
    password: str = Field(..., description="密码")


class TokenResponse(BaseModel):
    """登录返回的 Token 信息。"""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserInfo(BaseModel):
    """用户信息（不含敏感字段）。"""

    id: int
    username: str
    phone: str | None
    email: str | None
    avatar: str | None
    status: int
    created_at: datetime | None = None
    roles: list[str] = Field(default_factory=list, description="角色编码列表")


class ChangePasswordRequest(BaseModel):
    """修改密码请求。"""

    old_password: str = Field(..., description="原密码")
    new_password: str = Field(..., min_length=8, max_length=72, description="新密码")

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("密码必须包含字母和数字")
        return v


class UpdateProfileRequest(BaseModel):
    """修改个人资料请求。"""

    username: str | None = Field(default=None, min_length=3, max_length=50)
    email: EmailStr | None = None
    phone: str | None = None
    avatar: str | None = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str | None) -> str | None:
        if v and not re.match(r"^1[3-9]\d{9}$", v):
            raise ValueError("手机号格式不正确")
        return v
