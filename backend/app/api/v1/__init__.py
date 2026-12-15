"""API v1 路由聚合。"""
from fastapi import APIRouter

from app.api.v1 import (
    auth,
    categories,
    products,
    search,
    cart,
    orders,
    addresses,
    seckill,
    reviews,
    upload,
    ai,
)
from app.api.v1.admin import (
    admin_router,
)

api_router = APIRouter()

# 用户端 API
api_router.include_router(auth.router)
api_router.include_router(categories.router)
api_router.include_router(products.router)
api_router.include_router(search.router)
api_router.include_router(cart.router)
api_router.include_router(orders.router)
api_router.include_router(addresses.router)
api_router.include_router(seckill.router)
api_router.include_router(reviews.router)
api_router.include_router(upload.router)
api_router.include_router(ai.router)

# 管理端 API
api_router.include_router(admin_router)
