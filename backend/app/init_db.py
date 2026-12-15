"""数据库初始化：建表 + 默认角色权限 + 超级管理员 + 示例商品。"""
from __future__ import annotations

import json
import logging

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import (  # noqa: F401
    Address, Cart, Category, InventoryLog, OperationLog, Order, OrderItem,
    Permission, Product, ProductSku, Review, Role, SeckillActivity,
    SeckillItem, User, user_roles, role_permissions,
)
from app.core.config import settings

logger = logging.getLogger(__name__)

# 默认权限定义（code 作为权限校验标识）
DEFAULT_PERMISSIONS = [
    # 系统
    {"name": "系统管理", "code": "system:manage", "type": "menu"},
    {"name": "操作日志", "code": "log:view", "type": "menu"},
    # 用户
    {"name": "用户查看", "code": "user:view", "type": "api"},
    {"name": "用户编辑", "code": "user:edit", "type": "api"},
    # 角色权限
    {"name": "角色管理", "code": "role:manage", "type": "api"},
    {"name": "权限管理", "code": "permission:manage", "type": "api"},
    # 商品
    {"name": "商品查看", "code": "product:view", "type": "api"},
    {"name": "商品编辑", "code": "product:edit", "type": "api"},
    {"name": "商品上下架", "code": "product:status", "type": "api"},
    {"name": "分类管理", "code": "category:manage", "type": "api"},
    # 库存
    {"name": "库存查看", "code": "inventory:view", "type": "api"},
    {"name": "库存编辑", "code": "inventory:edit", "type": "api"},
    # 订单
    {"name": "订单查看", "code": "order:view", "type": "api"},
    {"name": "订单处理", "code": "order:edit", "type": "api"},
    {"name": "退款处理", "code": "order:refund", "type": "api"},
    # 秒杀
    {"name": "秒杀管理", "code": "seckill:manage", "type": "api"},
    # 数据统计
    {"name": "数据统计", "code": "dashboard:view", "type": "api"},
]

# 默认角色与权限映射
ROLE_PERMISSIONS = {
    "SUPER_ADMIN": [p["code"] for p in DEFAULT_PERMISSIONS],  # 全部
    "PRODUCT_ADMIN": [
        "product:view", "product:edit", "product:status", "category:manage",
        "dashboard:view",
    ],
    "ORDER_ADMIN": [
        "order:view", "order:edit", "order:refund", "dashboard:view",
    ],
    "INVENTORY_ADMIN": [
        "inventory:view", "inventory:edit", "dashboard:view",
    ],
    "OPERATION_ADMIN": [
        "seckill:manage", "product:view", "dashboard:view",
    ],
    "CUSTOMER_SERVICE": [
        "user:view", "order:view", "order:refund", "dashboard:view",
    ],
    # 普通用户：前台购物用户，无后台管理权限
    "CUSTOMER": [],
}

ROLE_NAMES = {
    "SUPER_ADMIN": "超级管理员",
    "PRODUCT_ADMIN": "商品管理员",
    "ORDER_ADMIN": "订单管理员",
    "INVENTORY_ADMIN": "库存管理员",
    "OPERATION_ADMIN": "运营管理员",
    "CUSTOMER_SERVICE": "客服",
    "CUSTOMER": "普通用户",
}


def init_db() -> None:
    """初始化数据库：建表并写入默认数据。"""
    # 建表
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # 权限
        existing_perms = {p.code for p in db.query(Permission).all()}
        for p in DEFAULT_PERMISSIONS:
            if p["code"] not in existing_perms:
                db.add(Permission(**p))
        db.flush()

        # 角色 + 权限关联
        all_perms = {perm.code: perm for perm in db.query(Permission).all()}
        existing_roles = {r.code: r for r in db.query(Role).all()}
        for code, name in ROLE_NAMES.items():
            role = existing_roles.get(code)
            if role is None:
                role = Role(name=name, code=code, description=name)
                db.add(role)
                db.flush()
            # 分配权限
            perm_codes = ROLE_PERMISSIONS[code]
            role.permissions = [all_perms[c] for c in perm_codes if c in all_perms]

        # 超级管理员
        admin = db.query(User).filter(User.username == settings.SUPER_ADMIN_USERNAME).first()
        if admin is None:
            admin = User(
                username=settings.SUPER_ADMIN_USERNAME,
                password_hash=hash_password(settings.SUPER_ADMIN_PASSWORD),
                phone=settings.SUPER_ADMIN_PHONE,
                email="admin@example.com",
                status=1,
            )
            db.add(admin)
            db.flush()
        # 绑定超级管理员角色
        super_role = db.query(Role).filter(Role.code == "SUPER_ADMIN").first()
        if super_role and super_role not in admin.roles:
            admin.roles.append(super_role)

        # 为所有未分配角色的用户（普通注册用户）回填“普通用户”角色
        customer_role = db.query(Role).filter(Role.code == "CUSTOMER").first()
        if customer_role is not None:
            for u in db.query(User).all():
                if not u.roles:
                    u.roles.append(customer_role)

        # 示例分类
        if db.query(Category).count() == 0:
            cats = [
                {"name": "手机数码", "sort": 1, "children": [
                    {"name": "手机", "sort": 1},
                    {"name": "耳机", "sort": 2},
                ]},
                {"name": "电脑办公", "sort": 2, "children": [
                    {"name": "笔记本", "sort": 1},
                    {"name": "平板", "sort": 2},
                ]},
                {"name": "服饰鞋包", "sort": 3, "children": [
                    {"name": "男装", "sort": 1},
                    {"name": "女装", "sort": 2},
                ]},
            ]
            for c in cats:
                parent = Category(name=c["name"], sort=c["sort"], parent_id=0)
                db.add(parent)
                db.flush()
                for sub in c["children"]:
                    db.add(Category(name=sub["name"], sort=sub["sort"], parent_id=parent.id))

        # 示例商品 + SKU
        if db.query(Product).count() == 0:
            cat_phone = db.query(Category).filter(Category.name == "手机").first()
            cat_laptop = db.query(Category).filter(Category.name == "笔记本").first()
            sample_products = [
                {
                    "name": "旗舰智能手机 Pro Max", "subtitle": "年度旗舰 性能怪兽",
                    "description": "搭载最新处理器，超大屏幕，长续航，专业影像系统。",
                    "category_id": cat_phone.id if cat_phone else 1, "brand": "TechPro",
                    "main_image": "https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=smartphone%20product%20photo&image_size=square",
                    "images": json.dumps([]),
                    "status": 1, "sales": 1520, "rating": 4.8, "sort": 1,
                    "skus": [
                        {"sku_code": "SP-001", "spec_json": json.dumps({"颜色": "曜石黑", "容量": "128GB"}),
                         "price": 4999, "original_price": 5499, "stock": 100, "warning_stock": 10},
                        {"sku_code": "SP-002", "spec_json": json.dumps({"颜色": "曜石黑", "容量": "256GB"}),
                         "price": 5499, "original_price": 5999, "stock": 80, "warning_stock": 10},
                        {"sku_code": "SP-003", "spec_json": json.dumps({"颜色": "雪山白", "容量": "128GB"}),
                         "price": 4999, "original_price": 5499, "stock": 50, "warning_stock": 10},
                    ],
                },
                {
                    "name": "轻薄笔记本电脑 Air", "subtitle": "轻薄便携 长续航",
                    "description": "14英寸高清屏，轻薄金属机身，全天候续航。",
                    "category_id": cat_laptop.id if cat_laptop else 1, "brand": "NoteBook",
                    "main_image": "https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=laptop%20product%20photo&image_size=square",
                    "images": json.dumps([]),
                    "status": 1, "sales": 860, "rating": 4.7, "sort": 2,
                    "skus": [
                        {"sku_code": "NB-001", "spec_json": json.dumps({"颜色": "深空灰", "配置": "16G+512G"}),
                         "price": 6999, "original_price": 7499, "stock": 60, "warning_stock": 5},
                        {"sku_code": "NB-002", "spec_json": json.dumps({"颜色": "银色", "配置": "16G+1T"}),
                         "price": 7999, "original_price": 8499, "stock": 40, "warning_stock": 5},
                    ],
                },
                {
                    "name": "无线降噪耳机", "subtitle": "主动降噪 沉浸体验",
                    "description": "主动降噪，Hi-Fi音质，30小时续航。",
                    "category_id": cat_phone.id if cat_phone else 1, "brand": "AudioX",
                    "main_image": "https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=wireless%20headphones%20product&image_size=square",
                    "images": json.dumps([]),
                    "status": 1, "sales": 2300, "rating": 4.9, "sort": 3,
                    "skus": [
                        {"sku_code": "HP-001", "spec_json": json.dumps({"颜色": "黑色"}),
                         "price": 899, "original_price": 1099, "stock": 200, "warning_stock": 20},
                    ],
                },
            ]
            for sp in sample_products:
                skus_data = sp.pop("skus")
                product = Product(**sp)
                db.add(product)
                db.flush()
                for s in skus_data:
                    db.add(ProductSku(product_id=product.id, **s))

        db.commit()
        logger.info("数据库初始化完成")
        print("数据库初始化完成：角色、权限、超级管理员、示例商品已就绪")
        print(f"  超级管理员: {settings.SUPER_ADMIN_USERNAME} / {settings.SUPER_ADMIN_PASSWORD}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db()
