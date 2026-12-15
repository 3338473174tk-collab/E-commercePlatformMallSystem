"""购物车、地址、订单相关 Schema。"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


# ========== 购物车 ==========
class CartItemOut(BaseModel):
    id: int
    sku_id: int
    product_id: int
    product_name: str
    sku_spec: str | None
    main_image: str | None
    price: float
    quantity: int
    subtotal: float
    selected: bool
    stock: int


class CartAddRequest(BaseModel):
    sku_id: int
    quantity: int = Field(default=1, ge=1)


class CartUpdateRequest(BaseModel):
    quantity: int | None = Field(default=None, ge=1)
    selected: bool | None = None


# ========== 地址 ==========
class AddressBase(BaseModel):
    receiver: str = Field(..., max_length=50)
    phone: str = Field(..., max_length=20)
    province: str
    city: str
    district: str
    town: str | None = None
    detail: str = Field(..., max_length=255)
    is_default: bool = False


class AddressCreate(AddressBase):
    pass


class AddressUpdate(BaseModel):
    receiver: str | None = None
    phone: str | None = None
    province: str | None = None
    city: str | None = None
    district: str | None = None
    town: str | None = None
    detail: str | None = None
    is_default: bool | None = None


class AddressOut(AddressBase):
    id: int

    class Config:
        from_attributes = True


# ========== 订单 ==========
class OrderItemOut(BaseModel):
    id: int
    product_id: int
    sku_id: int
    product_name: str
    sku_spec: str | None
    price: float
    quantity: int
    subtotal: float
    main_image: str | None = None


class OrderOut(BaseModel):
    id: int
    order_no: str
    total_amount: float
    pay_amount: float
    status: int
    status_text: str
    receiver: str
    phone: str
    address: str
    tracking_no: str | None
    remark: str | None = None
    items: list[OrderItemOut] = []
    created_at: datetime
    paid_at: datetime | None = None
    shipped_at: datetime | None = None
    completed_at: datetime | None = None

    class Config:
        from_attributes = True


class OrderCreateRequest(BaseModel):
    address_id: int
    remark: str | None = None
    # 可选：指定购物车条目 ID；不传则使用已选中的
    cart_item_ids: list[int] | None = None


class OrderCreateItem(BaseModel):
    """直接购买（非购物车）的条目。"""
    sku_id: int
    quantity: int = Field(ge=1)


class OrderDirectCreateRequest(BaseModel):
    """立即购买：直接传 SKU 和数量。"""
    address_id: int
    items: list[OrderCreateItem]
    remark: str | None = None
