"""订单 API 路由（需登录）。"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.dependencies import CurrentUser, DBSession
from app.schemas.common import success
from app.schemas.order import OrderCreateRequest, OrderDirectCreateRequest
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["订单"])


@router.post("")
def create_order(req: OrderCreateRequest, current_user: CurrentUser, db: DBSession):
    """从购物车创建订单。"""
    svc = OrderService(db)
    order = svc.create_from_cart(current_user.id, req)
    return success(order.model_dump(), "订单创建成功")


@router.post("/direct")
def create_order_direct(req: OrderDirectCreateRequest, current_user: CurrentUser, db: DBSession):
    """立即购买（不经过购物车）。"""
    svc = OrderService(db)
    order = svc.create_direct(current_user.id, req)
    return success(order.model_dump(), "订单创建成功")


@router.get("")
def list_orders(
    current_user: CurrentUser, db: DBSession,
    status: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
):
    """我的订单列表。"""
    svc = OrderService(db)
    return success(svc.list_orders(current_user.id, status, page, page_size))


@router.get("/{order_id}")
def order_detail(order_id: int, current_user: CurrentUser, db: DBSession):
    svc = OrderService(db)
    return success(svc.get_order(current_user.id, order_id).model_dump())


@router.post("/{order_id}/cancel")
def cancel_order(order_id: int, current_user: CurrentUser, db: DBSession):
    svc = OrderService(db)
    svc.cancel(current_user.id, order_id)
    return success(message="订单已取消")


@router.post("/{order_id}/confirm")
def confirm_order(order_id: int, current_user: CurrentUser, db: DBSession):
    svc = OrderService(db)
    svc.confirm_receipt(current_user.id, order_id)
    return success(message="已确认收货")


@router.post("/{order_id}/pay")
def pay_order(order_id: int, current_user: CurrentUser, db: DBSession):
    """模拟支付。"""
    svc = OrderService(db)
    svc.pay(current_user.id, order_id)
    return success(message="支付成功")
