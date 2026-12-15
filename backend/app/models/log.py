"""库存流水与操作日志模型。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from app.core.database import Base


class InventoryLog(Base):
    """库存流水表。"""

    __tablename__ = "inventory_logs"

    id = Column(Integer, primary_key=True, index=True)
    sku_id = Column(Integer, ForeignKey("product_skus.id"), nullable=False, index=True)
    type = Column(String(20), nullable=False, comment="类型 in/out/adjust/lock/release/sold")
    quantity = Column(Integer, nullable=False, comment="变动数量(正增负减)")
    before_stock = Column(Integer, nullable=False, comment="变动前库存")
    after_stock = Column(Integer, nullable=False, comment="变动后库存")
    reason = Column(String(255), nullable=True, comment="变动原因")
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="操作人ID")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class OperationLog(Base):
    """操作日志表。"""

    __tablename__ = "operation_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    module = Column(String(50), nullable=True, comment="模块")
    action = Column(String(100), nullable=True, comment="操作")
    target = Column(String(255), nullable=True, comment="操作对象")
    description = Column(String(500), nullable=True, comment="操作描述")
    method = Column(String(20), nullable=True, comment="请求方法")
    path = Column(String(255), nullable=True, comment="请求路径")
    ip = Column(String(50), nullable=True, comment="IP地址")
    request_data = Column(Text, nullable=True, comment="请求参数")
    result = Column(String(20), nullable=True, comment="结果 success/fail")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
