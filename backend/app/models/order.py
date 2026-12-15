"""订单与订单明细模型。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base

# 订单状态常量
ORDER_STATUS_PENDING_PAY = 1       # 待支付
ORDER_STATUS_PAID = 2              # 已支付
ORDER_STATUS_PENDING_SHIP = 3      # 待发货
ORDER_STATUS_SHIPPED = 4           # 已发货
ORDER_STATUS_IN_TRANSIT = 5        # 运输中
ORDER_STATUS_COMPLETED = 6         # 已完成
ORDER_STATUS_CANCELLED = 7         # 已取消
ORDER_STATUS_REFUNDING = 8         # 退款中
ORDER_STATUS_REFUNDED = 9          # 已退款
ORDER_STATUS_AFTER_SALE = 10       # 售后中

ORDER_STATUS_MAP = {
    ORDER_STATUS_PENDING_PAY: "待支付",
    ORDER_STATUS_PAID: "待发货",
    ORDER_STATUS_PENDING_SHIP: "待发货",
    ORDER_STATUS_SHIPPED: "已发货",
    ORDER_STATUS_IN_TRANSIT: "运输中",
    ORDER_STATUS_COMPLETED: "已完成",
    ORDER_STATUS_CANCELLED: "已取消",
    ORDER_STATUS_REFUNDING: "退款中",
    ORDER_STATUS_REFUNDED: "已退款",
    ORDER_STATUS_AFTER_SALE: "售后中",
}


class Order(Base):
    """订单表。"""

    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(64), unique=True, nullable=False, index=True, comment="订单号")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    total_amount = Column(Float, nullable=False, comment="订单总额")
    pay_amount = Column(Float, nullable=False, comment="实付金额")
    status = Column(Integer, default=ORDER_STATUS_PENDING_PAY, nullable=False, index=True, comment="订单状态")
    receiver = Column(String(50), nullable=False, comment="收货人")
    phone = Column(String(20), nullable=False, comment="收货手机号")
    address = Column(String(500), nullable=False, comment="完整收货地址")
    remark = Column(String(500), nullable=True, comment="订单备注")
    tracking_no = Column(String(100), nullable=True, comment="物流单号")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    paid_at = Column(DateTime, nullable=True)
    shipped_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)

    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    """订单明细表。"""

    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    sku_id = Column(Integer, ForeignKey("product_skus.id"), nullable=False)
    product_name = Column(String(200), nullable=False, comment="商品名称快照")
    sku_spec = Column(String(255), nullable=True, comment="SKU规格快照")
    price = Column(Float, nullable=False, comment="成交单价快照")
    quantity = Column(Integer, nullable=False, comment="数量")
    subtotal = Column(Float, nullable=False, comment="小计")

    order = relationship("Order", back_populates="items")
