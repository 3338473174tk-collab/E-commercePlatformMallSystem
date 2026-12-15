"""安全相关工具：密码哈希与 JWT 签发验证。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings
from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException


def hash_password(password: str) -> str:
    """对明文密码进行 bcrypt 哈希。"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证明文密码与哈希是否匹配。"""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except Exception:
        return False


def create_access_token(
    subject: str | int,
    extra: dict[str, Any] | None = None,
    expires_minutes: int | None = None,
) -> str:
    """签发 JWT 访问令牌。

    Args:
        subject: 主题（通常为用户 ID）。
        extra: 额外载荷字段（如 username、role）。
        expires_minutes: 过期分钟数，默认使用配置。
    """
    expire_minutes = expires_minutes or settings.JWT_EXPIRE_MINUTES
    expire = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """解析并验证 JWT。

    Raises:
        BizException: Token 无效或过期。
    """
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise BizException(ErrorCode.TOKEN_EXPIRED, "登录已过期，请重新登录") from exc
    except JWTError as exc:
        raise BizException(ErrorCode.TOKEN_INVALID, "无效的登录凭证") from exc
