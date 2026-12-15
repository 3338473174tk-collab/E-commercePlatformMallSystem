"""订单服务：创建订单、状态流转、查询。"""
from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.models import (
    Address, Cart, Order, OrderItem, Product, ProductSku,
)
from app.models.order import (
    ORDER_STATUS_CANCELLED, ORDER_STATUS_COMPLETED, ORDER_STATUS_MAP,
    ORDER_STATUS_PAID, ORDER_STATUS_PENDING_PAY, ORDER_STATUS_PENDING_SHIP,
    ORDER_STATUS_SHIPPED,
)
from app.schemas.common import page_result
from app.schemas.order import (
    OrderCreateItem, OrderCreateRequest, OrderDirectCreateRequest, OrderItemOut,
    OrderOut,
)
from app.services.inventory_service import InventoryService

logger = logging.getLogger(__name__)


class OrderService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_from_cart(self, user_id: int, req: OrderCreateRequest) -> OrderOut:
        """从购物车创建订单。"""
        # 校验地址
        address = self._validate_address(user_id, req.address_id)
        # 取选中的购物车条目（或指定的）
        query = self.db.query(Cart).filter(Cart.user_id == user_id)
        if req.cart_item_ids:
            query = query.filter(Cart.id.in_(req.cart_item_ids))
        else:
            query = query.filter(Cart.selected == True)  # noqa: E712
        cart_items = query.all()
        if not cart_items:
            raise BizException(ErrorCode.PARAM_ERROR, "请选择要结算的商品")
        return self._create_order(user_id, address, cart_items, req.remark)

    def create_direct(self, user_id: int, req: OrderDirectCreateRequest) -> OrderOut:
        """立即购买（不经过购物车）。"""
        address = self._validate_address(user_id, req.address_id)
        # 构造临时购物车条目
        cart_items = []
        for item in req.items:
            c = Cart(user_id=user_id, sku_id=item.sku_id, quantity=item.quantity, selected=True)
            cart_items.append(c)
        return self._create_order(user_id, address, cart_items, req.remark)

    def _validate_address(self, user_id: int, address_id: int) -> Address:
        address = self.db.query(Address).filter(
            Address.id == address_id, Address.user_id == user_id
        ).first()
        if address is None:
            raise BizException(ErrorCode.ADDRESS_NOT_FOUND, "收货地址不存在")
        return address

    def _create_order(self, user_id: int, address: Address, cart_items: list[Cart],
                      remark: str | None) -> OrderOut:
        """核心下单逻辑：校验、扣库存、建单、清购物车（事务）。"""
        inv_svc = InventoryService(self.db)
        order_items: list[dict] = []
        total_amount = 0.0
        cart_ids_to_remove: list[int] = []

        try:
            for c in cart_items:
                sku = self.db.query(ProductSku).filter(ProductSku.id == c.sku_id).first()
                if sku is None:
                    raise BizException(ErrorCode.SKU_NOT_FOUND, "SKU 不存在")
                if sku.status == 0:
                    raise BizException(ErrorCode.SKU_OFFLINE, "商品已下架")
                product = self.db.query(Product).filter(Product.id == sku.product_id).first()
                if product is None or product.status == 0:
                    raise BizException(ErrorCode.PRODUCT_OFFLINE, "商品已下架")
                # 后端重新取价，不信任前端
                price = sku.price
                quantity = c.quantity
                subtotal = round(price * quantity, 2)
                total_amount += subtotal
                order_items.append({
                    "product_id": sku.product_id,
                    "sku_id": sku.id,
                    "product_name": product.name,
                    "sku_spec": sku.spec_json,
                    "price": price,
                    "quantity": quantity,
                    "subtotal": subtotal,
                })
                # 原子扣减库存（防超卖）
                inv_svc.deduct_stock(sku.id, quantity, reason="订单扣减")
                if c.id:
                    cart_ids_to_remove.append(c.id)

            # 创建订单
            order_no = self._gen_order_no()
            order = Order(
                order_no=order_no, user_id=user_id,
                total_amount=round(total_amount, 2),
                pay_amount=round(total_amount, 2),
                status=ORDER_STATUS_PENDING_PAY,
                receiver=address.receiver, phone=address.phone,
                address=f"{address.province}{address.city}{address.district}{address.detail}",
                remark=remark,
            )
            self.db.add(order)
            self.db.flush()
            for oi in order_items:
                self.db.add(OrderItem(order_id=order.id, **oi))
            # 清除已下单的购物车条目
            if cart_ids_to_remove:
                self.db.query(Cart).filter(Cart.id.in_(cart_ids_to_remove)).delete(
                    synchronize_session=False
                )
            self.db.commit()
            self.db.refresh(order)
            return self._to_order_out(order)
        except BizException:
            self.db.rollback()
            raise
        except Exception as exc:
            self.db.rollback()
            logger.exception("创建订单异常")
            raise BizException(ErrorCode.INTERNAL_ERROR, "下单失败，请稍后重试") from exc

    def _gen_order_no(self) -> str:
        """生成订单号：时间戳 + UUID 后缀。"""
        ts = time.strftime("%Y%m%d%H%M%S")
        suffix = uuid.uuid4().hex[:8].upper()
        return f"{ts}{suffix}"

    def list_orders(self, user_id: int, status: int | None, page: int, page_size: int) -> dict:
        query = self.db.query(Order).filter(Order.user_id == user_id)
        if status is not None:
            query = query.filter(Order.status == status)
        query = query.order_by(Order.id.desc())
        total = query.count()
        orders = query.offset((page - 1) * page_size).limit(page_size).all()
        product_map = self._load_product_map(orders)
        items = [self._to_order_out(o, product_map).model_dump() for o in orders]
        return page_result(items, total, page, page_size)

    def get_order(self, user_id: int, order_id: int) -> OrderOut:
        order = self.db.query(Order).filter(
            Order.id == order_id, Order.user_id == user_id
        ).first()
        if order is None:
            raise BizException(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
        product_map = self._load_product_map([order])
        return self._to_order_out(order, product_map)

    def _load_product_map(self, orders: list[Order]) -> dict[int, Product]:
        """批量加载订单关联的商品，避免 N+1 查询。"""
        pids = {i.product_id for o in orders for i in o.items}
        if not pids:
            return {}
        products = self.db.query(Product).filter(Product.id.in_(pids)).all()
        return {p.id: p for p in products}

    def cancel(self, user_id: int, order_id: int) -> None:
        """取消订单（仅待支付状态可取消）。"""
        order = self.db.query(Order).filter(
            Order.id == order_id, Order.user_id == user_id
        ).first()
        if order is None:
            raise BizException(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
        if order.status not in (ORDER_STATUS_PENDING_PAY, ORDER_STATUS_PAID):
            raise BizException(ErrorCode.ORDER_STATUS_ERROR, "当前状态不可取消")
        # 释放库存
        inv_svc = InventoryService(self.db)
        for item in order.items:
            inv_svc.release_stock(item.sku_id, item.quantity, reason="订单取消释放")
        order.status = ORDER_STATUS_CANCELLED
        order.cancelled_at = datetime.utcnow()
        self.db.commit()

    def confirm_receipt(self, user_id: int, order_id: int) -> None:
        """确认收货。"""
        order = self.db.query(Order).filter(
            Order.id == order_id, Order.user_id == user_id
        ).first()
        if order is None:
            raise BizException(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
        if order.status != ORDER_STATUS_SHIPPED:
            raise BizException(ErrorCode.ORDER_STATUS_ERROR, "当前状态不可确认收货")
        order.status = ORDER_STATUS_COMPLETED
        order.completed_at = datetime.utcnow()
        self.db.commit()

    def pay(self, user_id: int, order_id: int) -> None:
        """模拟支付。"""
        order = self.db.query(Order).filter(
            Order.id == order_id, Order.user_id == user_id
        ).first()
        if order is None:
            raise BizException(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
        if order.status != ORDER_STATUS_PENDING_PAY:
            raise BizException(ErrorCode.ORDER_STATUS_ERROR, "订单状态异常")
        order.status = ORDER_STATUS_PAID
        order.paid_at = datetime.utcnow()
        # 累加商品销量
        for item in order.items:
            product = self.db.query(Product).filter(Product.id == item.product_id).first()
            if product:
                product.sales = (product.sales or 0) + item.quantity
        self.db.commit()

    def _to_order_out(self, order: Order, product_map: dict[int, Product] | None = None) -> OrderOut:
        return OrderOut(
            id=order.id, order_no=order.order_no,
            total_amount=order.total_amount, pay_amount=order.pay_amount,
            status=order.status, status_text=ORDER_STATUS_MAP.get(order.status, "未知"),
            receiver=order.receiver, phone=order.phone, address=order.address,
            tracking_no=order.tracking_no,
            items=[OrderItemOut(
                id=i.id, product_id=i.product_id, sku_id=i.sku_id,
                product_name=i.product_name, sku_spec=i.sku_spec,
                price=i.price, quantity=i.quantity, subtotal=i.subtotal,
                main_image=(product_map or {}).get(i.product_id, Product()).main_image if product_map is not None else None,
            ) for i in order.items],
            created_at=order.created_at,
        )
