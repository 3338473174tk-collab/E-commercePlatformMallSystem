"""请求日志中间件：记录请求 ID、耗时、状态，脱敏敏感信息。"""
from __future__ import annotations

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("request")

# 需要脱敏的字段
_SENSITIVE_FIELDS = {"password", "password_hash", "token", "authorization"}


def _mask_sensitive(data: str) -> str:
    """对日志中的敏感字段做脱敏处理（简单替换）。"""
    masked = data
    for field in _SENSITIVE_FIELDS:
        # 粗略脱敏：将 password/token 字段值替换
        import re

        masked = re.sub(
            rf'("{field}"\s*:\s*)"[^"]*"',
            r'\1"***"',
            masked,
            flags=re.IGNORECASE,
        )
    return masked


class RequestLogMiddleware(BaseHTTPMiddleware):
    """请求日志中间件。"""

    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[override]
        request_id = str(uuid.uuid4())
        start = time.time()
        request.state.request_id = request_id

        # 跳过静态资源与文档
        path = request.url.path
        skip = path.startswith(("/docs", "/redoc", "/openapi.json", "/static"))

        response = await call_next(request)
        elapsed = (time.time() - start) * 1000

        if not skip:
            logger.info(
                "request_id=%s method=%s path=%s status=%s elapsed=%.1fms ip=%s",
                request_id,
                request.method,
                path,
                response.status_code,
                elapsed,
                request.client.host if request.client else "-",
            )
        response.headers["X-Request-ID"] = request_id
        return response
