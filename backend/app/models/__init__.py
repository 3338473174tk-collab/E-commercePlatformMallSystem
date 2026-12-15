"""数据模型包 - 统一导入所有模型以便 Base.metadata 识别。"""
from app.models.user import Permission, Role, User, user_roles, role_permissions
from app.models.category import Category
from app.models.product import Product, ProductSku
from app.models.cart import Cart
from app.models.address import Address
from app.models.order import Order, OrderItem
from app.models.seckill import SeckillActivity, SeckillItem
from app.models.review import Review
from app.models.log import InventoryLog, OperationLog

__all__ = [
    "User", "Role", "Permission", "user_roles", "role_permissions",
    "Category",
    "Product", "ProductSku",
    "Cart",
    "Address",
    "Order", "OrderItem",
    "SeckillActivity", "SeckillItem",
    "Review",
    "InventoryLog", "OperationLog",
]
