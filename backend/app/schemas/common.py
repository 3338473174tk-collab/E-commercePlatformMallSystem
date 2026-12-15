"""通用 Pydantic Schema：统一响应、分页等。"""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

from app.core.error_codes import ErrorCode

T = TypeVar("T")


class ResponseModel(BaseModel, Generic[T]):
    """统一 API 响应模型。"""

    code: int = Field(default=ErrorCode.SUCCESS.value, description="业务状态码，0 表示成功")
    message: str = Field(default="success", description="提示信息")
    data: T | None = Field(default=None, description="业务数据")


class PageParams(BaseModel):
    """分页查询参数。"""

    page: int = Field(default=1, ge=1, description="页码，从 1 开始")
    page_size: int = Field(default=10, ge=1, le=100, description="每页条数")


class PageResult(BaseModel, Generic[T]):
    """分页结果。"""

    items: list[T] = Field(default_factory=list, description="数据列表")
    total: int = Field(default=0, description="总条数")
    page: int = Field(default=1, description="当前页码")
    page_size: int = Field(default=10, description="每页条数")
    total_pages: int = Field(default=0, description="总页数")


def success(data: Any = None, message: str = "success") -> dict[str, Any]:
    """构造成功响应。"""
    return {"code": ErrorCode.SUCCESS.value, "message": message, "data": data}


def page_result(
    items: list[Any],
    total: int,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    """构造分页响应数据。"""
    total_pages = (total + page_size - 1) // page_size if page_size else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
