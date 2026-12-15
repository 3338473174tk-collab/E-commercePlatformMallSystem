"""商品与 SKU 模型。"""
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


class Product(Base):
    """商品表。"""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True, comment="商品名称")
    subtitle = Column(String(200), nullable=True, comment="副标题")
    description = Column(Text, nullable=True, comment="商品描述")
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False, index=True, comment="分类ID")
    brand = Column(String(100), nullable=True, index=True, comment="品牌")
    main_image = Column(String(500), nullable=True, comment="主图URL")
    images = Column(Text, nullable=True, comment="轮播图URL列表(JSON数组)")
    status = Column(Integer, default=1, nullable=False, index=True, comment="状态 1上架 0下架")
    sales = Column(Integer, default=0, nullable=False, comment="销量")
    rating = Column(Float, default=5.0, nullable=False, comment="评分")
    sort = Column(Integer, default=0, nullable=False, comment="排序")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    category = relationship("Category")
    skus = relationship("ProductSku", back_populates="product", cascade="all, delete-orphan")


class ProductSku(Base):
    """商品 SKU 表。"""

    __tablename__ = "product_skus"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    sku_code = Column(String(64), unique=True, nullable=False, comment="SKU编码")
    spec_json = Column(Text, nullable=True, comment="规格JSON，如 {\"颜色\":\"黑色\",\"容量\":\"128GB\"}")
    price = Column(Float, nullable=False, comment="销售价")
    original_price = Column(Float, nullable=True, comment="原价")
    stock = Column(Integer, default=0, nullable=False, comment="可用库存")
    locked_stock = Column(Integer, default=0, nullable=False, comment="锁定库存")
    sold_count = Column(Integer, default=0, nullable=False, comment="已售数量")
    warning_stock = Column(Integer, default=10, nullable=False, comment="预警库存")
    status = Column(Integer, default=1, nullable=False, comment="状态 1正常 0停用")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    product = relationship("Product", back_populates="skus")
