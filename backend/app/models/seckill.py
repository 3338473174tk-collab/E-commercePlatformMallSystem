"""秒杀活动与秒杀商品模型。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)

from app.core.database import Base

# 秒杀活动状态
SECKILL_STATUS_NOT_STARTED = 0  # 未开始
SECKILL_STATUS_RUNNING = 1      # 进行中
SECKILL_STATUS_ENDED = 2        # 已结束
SECKILL_STATUS_DISABLED = 3     # 已停用


class SeckillActivity(Base):
    """秒杀活动表。"""

    __tablename__ = "seckill_activities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, comment="活动名称")
    start_time = Column(DateTime, nullable=False, index=True, comment="开始时间")
    end_time = Column(DateTime, nullable=False, index=True, comment="结束时间")
    status = Column(Integer, default=SECKILL_STATUS_NOT_STARTED, nullable=False, comment="状态")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class SeckillItem(Base):
    """秒杀商品表。"""

    __tablename__ = "seckill_items"

    id = Column(Integer, primary_key=True, index=True)
    activity_id = Column(Integer, ForeignKey("seckill_activities.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    sku_id = Column(Integer, ForeignKey("product_skus.id"), nullable=False)
    seckill_price = Column(Float, nullable=False, comment="秒杀价")
    stock = Column(Integer, nullable=False, comment="秒杀库存")
    limit_per_user = Column(Integer, default=1, nullable=False, comment="每人限购数量")
    sold_count = Column(Integer, default=0, nullable=False, comment="已售数量")
