"""管理端 API 路由聚合。"""
from fastapi import APIRouter

from app.api.v1.admin import (
    dashboard, users, roles, products, categories,
    inventory, orders, seckill, reviews, logs, search,
)

admin_router = APIRouter(prefix="/admin", tags=["管理后台"])

admin_router.include_router(dashboard.router)
admin_router.include_router(users.router)
admin_router.include_router(roles.router)
admin_router.include_router(products.router)
admin_router.include_router(categories.router)
admin_router.include_router(inventory.router)
admin_router.include_router(orders.router)
admin_router.include_router(seckill.router)
admin_router.include_router(reviews.router)
admin_router.include_router(logs.router)
admin_router.include_router(search.router)
