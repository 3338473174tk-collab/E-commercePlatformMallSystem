"""商品与 SKU 相关 Schema。"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SkuOut(BaseModel):
    id: int
    product_id: int
    sku_code: str
    spec_json: str | None
    spec_value: str | None = None  # 规格展示名：把 spec_json 解析后的值用 " / " 拼接
    price: float
    original_price: float | None
    stock: int
    locked_stock: int
    sold_count: int
    warning_stock: int
    status: int

    class Config:
        from_attributes = True


class SkuCreate(BaseModel):
    sku_code: str
    spec_json: str | None = None
    price: float
    original_price: float | None = None
    stock: int = 0
    warning_stock: int = 10
    status: int = 1


class SkuUpdate(BaseModel):
    sku_code: str | None = None
    spec_json: str | None = None
    price: float | None = None
    original_price: float | None = None
    stock: int | None = None
    warning_stock: int | None = None
    status: int | None = None


class ProductListOut(BaseModel):
    id: int
    name: str
    subtitle: str | None
    brand: str | None
    category_id: int
    main_image: str | None
    status: int
    sales: int
    rating: float
    price: float | None = None
    original_price: float | None = None
    stock: int | None = None

    class Config:
        from_attributes = True


class ProductDetailOut(ProductListOut):
    description: str | None
    images: str | None
    skus: list[SkuOut] = Field(default_factory=list)
    created_at: datetime

    class Config:
        from_attributes = True


class ProductCreate(BaseModel):
    name: str
    subtitle: str | None = None
    description: str | None = None
    category_id: int
    brand: str | None = None
    main_image: str
    images: str | None = None
    status: int = 1
    sort: int = 0
    price: float
    stock: int
    skus: list[SkuCreate] = Field(default_factory=list)


class ProductUpdate(BaseModel):
    name: str | None = None
    subtitle: str | None = None
    description: str | None = None
    category_id: int | None = None
    brand: str | None = None
    main_image: str | None = None
    images: str | None = None
    status: int | None = None
    sort: int | None = None
    # 以下为 SKU 级字段：后台编辑表单按"主 SKU"维护，提交时同步到第一个 SKU
    price: float | None = None
    original_price: float | None = None
    stock: int | None = None


class ProductQuery(BaseModel):
    """商品列表查询参数。"""
    category_id: int | None = None
    brand: str | None = None
    keyword: str | None = None
    min_price: float | None = None
    max_price: float | None = None
    in_stock: bool | None = None
    sort: str = Field(default="default", description="default|sales|price_asc|price_desc|newest")
    page: int = 1
    page_size: int = 10
