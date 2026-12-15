"""业务异常定义与全局异常处理。"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.error_codes import ERROR_HTTP_STATUS, ErrorCode

logger = logging.getLogger(__name__)


class BizException(Exception):
    """业务异常基类。

    所有可控的业务错误均应抛出此异常，由全局处理器统一返回标准格式。
    """

    def __init__(
        self,
        code: ErrorCode = ErrorCode.BAD_REQUEST,
        message: str = "",
        data: Any = None,
    ) -> None:
        self.code = code
        self.message = message or code.name
        self.data = data
        super().__init__(self.message)

    @property
    def http_status(self) -> int:
        """获取错误码对应的 HTTP 状态码。"""
        return ERROR_HTTP_STATUS.get(self.code, 400)

    def to_dict(self) -> dict[str, Any]:
        """转换为标准响应体。"""
        return {"code": self.code.value, "message": self.message, "data": self.data}


def register_exception_handlers(app: FastAPI) -> None:
    """为 FastAPI 应用注册全局异常处理器。"""

    @app.exception_handler(BizException)
    async def biz_exception_handler(_: Request, exc: BizException) -> JSONResponse:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # 提取第一个校验错误信息，友好提示
        errors = exc.errors()
        first_msg = "参数校验失败"
        if errors:
            loc = errors[0].get("loc", [])
            msg = errors[0].get("msg", "")
            field = ".".join(str(x) for x in loc if x != "body")
            first_msg = f"{field}: {msg}" if field else msg
        return JSONResponse(
            status_code=400,
            content={
                "code": ErrorCode.VALIDATION_ERROR.value,
                "message": first_msg,
                "data": None,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        # 未捕获异常：记录日志，不向用户暴露堆栈
        logger.exception("未处理的异常: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "code": ErrorCode.INTERNAL_ERROR.value,
                "message": "服务器内部错误，请稍后重试",
                "data": None,
            },
        )
