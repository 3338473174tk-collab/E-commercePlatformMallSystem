"""商品评价模型。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from app.core.database import Base


class Review(Base):
    """商品评价表。"""

    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    rating = Column(Integer, default=5, nullable=False, comment="评分 1-5")
    content = Column(Text, nullable=True, comment="评价内容")
    images = Column(Text, nullable=True, comment="评价图片JSON数组")
    status = Column(Integer, default=1, nullable=False, comment="状态 1显示 0隐藏")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
