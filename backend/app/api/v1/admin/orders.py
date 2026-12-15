"""后台订单管理 API。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.dependencies import DBSession, require_permission
from app.models import Order, OrderItem, User
from app.models.order import (
    ORDER_STATUS_COMPLETED, ORDER_STATUS_MAP, ORDER_STATUS_PAID,
    ORDER_STATUS_PENDING_SHIP, ORDER_STATUS_REFUNDED, ORDER_STATUS_REFUNDING,
    ORDER_STATUS_SHIPPED,
)
from app.schemas.common import page_result, success
from app.services.inventory_service import InventoryService

router = APIRouter(prefix="/orders", dependencies=[Depends(require_permission("order:view"))])


class ShipRequest(BaseModel):
    tracking_no: str


@router.get("")
def list_orders(db: DBSession, status: int | None = None, keyword: str | None = None,
                page: int = Query(default=1, ge=1),
                page_size: int = Query(default=10, ge=1, le=100)):
    query = db.query(Order)
    if status is not None:
        query = query.filter(Order.status == status)
    if keyword:
        from sqlalchemy import or_
        like = f"%{keyword}%"
        query = query.filter(or_(Order.order_no.like(like), Order.receiver.like(like), Order.phone.like(like)))
    total = query.count()
    orders = query.order_by(Order.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    # 批量补用户名
    user_ids = {o.user_id for o in orders}
    user_map = {
        u.id: u.username
        for u in db.query(User).filter(User.id.in_(user_ids)).all()
    } if user_ids else {}

    # 批量统计每单商品件数
    order_ids = [o.id for o in orders]
    count_map: dict[int, int] = {}
    if order_ids:
        from sqlalchemy import func
        rows = (
            db.query(OrderItem.order_id, func.sum(OrderItem.quantity))
            .filter(OrderItem.order_id.in_(order_ids))
            .group_by(OrderItem.order_id)
            .all()
        )
        count_map = {oid: int(qty or 0) for oid, qty in rows}

    items = [{
        "id": o.id, "order_no": o.order_no, "user_id": o.user_id,
        "username": user_map.get(o.user_id, f"用户{o.user_id}"),
        "total_amount": o.total_amount, "pay_amount": o.pay_amount,
        "total_count": count_map.get(o.id, 0),
        "status": o.status, "status_text": ORDER_STATUS_MAP.get(o.status, "未知"),
        "receiver": o.receiver, "phone": o.phone,
        "created_at": o.created_at.isoformat() if o.created_at else None,
    } for o in orders]
    return success(page_result(items, total, page, page_size))


@router.get("/{order_id}")
def order_detail(order_id: int, db: DBSession):
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise BizException(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
    items = db.query(OrderItem).filter(OrderItem.order_id == order_id).all()
    user = db.query(User).filter(User.id == order.user_id).first()
    return success({
        "id": order.id, "order_no": order.order_no,
        "username": user.username if user else f"用户{order.user_id}",
        "total_amount": order.total_amount, "pay_amount": order.pay_amount,
        "total_count": sum(i.quantity for i in items),
        "status": order.status, "status_text": ORDER_STATUS_MAP.get(order.status, "未知"),
        "receiver": order.receiver, "phone": order.phone, "address": order.address,
        "tracking_no": order.tracking_no, "remark": order.remark,
        "items": [{
            "id": i.id, "product_name": i.product_name, "sku_spec": i.sku_spec,
            "price": i.price, "quantity": i.quantity, "subtotal": i.subtotal,
        } for i in items],
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
        "shipped_at": order.shipped_at.isoformat() if order.shipped_at else None,
    })


@router.put("/{order_id}/status", dependencies=[Depends(require_permission("order:edit"))])
def update_status(order_id: int, status: int, db: DBSession):
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise BizException(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
    order.status = status
    db.commit()
    return success(message="状态已更新")


@router.post("/{order_id}/ship", dependencies=[Depends(require_permission("order:edit"))])
def ship_order(order_id: int, req: ShipRequest, db: DBSession):
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise BizException(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
    if order.status != ORDER_STATUS_PAID and order.status != ORDER_STATUS_PENDING_SHIP:
        raise BizException(ErrorCode.ORDER_STATUS_ERROR, "当前状态不可发货")
    order.status = ORDER_STATUS_SHIPPED
    order.tracking_no = req.tracking_no
    order.shipped_at = datetime.utcnow()
    db.commit()
    return success(message="发货成功")


@router.post("/{order_id}/refund", dependencies=[Depends(require_permission("order:refund"))])
def refund_order(order_id: int, db: DBSession):
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise BizException(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
    # 释放库存
    inv_svc = InventoryService(db)
    items = db.query(OrderItem).filter(OrderItem.order_id == order_id).all()
    for item in items:
        inv_svc.release_stock(item.sku_id, item.quantity, reason="退款释放")
    order.status = ORDER_STATUS_REFUNDED
    db.commit()
    return success(message="退款成功")
