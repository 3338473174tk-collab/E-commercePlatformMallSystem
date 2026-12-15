"""收货地址模型。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class Address(Base):
    """收货地址表。"""

    __tablename__ = "addresses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    receiver = Column(String(50), nullable=False, comment="收货人")
    phone = Column(String(20), nullable=False, comment="手机号")
    province = Column(String(50), nullable=False, comment="省")
    city = Column(String(50), nullable=False, comment="市")
    district = Column(String(50), nullable=False, comment="区/县")
    town = Column(String(80), nullable=True, comment="镇/街道")
    detail = Column(String(255), nullable=False, comment="详细地址")
    is_default = Column(Boolean, default=False, nullable=False, comment="是否默认")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User")
