"""商品分类模型。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class Category(Base):
    """商品分类（支持三级）。"""

    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    parent_id = Column(Integer, ForeignKey("categories.id"), default=0, nullable=False, index=True, comment="父分类ID，0为顶级")
    name = Column(String(100), nullable=False, comment="分类名称")
    sort = Column(Integer, default=0, nullable=False, comment="排序")
    status = Column(Integer, default=1, nullable=False, comment="状态 1启用 0禁用")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    parent = relationship("Category", remote_side=[id], backref="children")
