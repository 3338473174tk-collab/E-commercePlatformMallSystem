"""购物车服务。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.models import Cart, Product, ProductSku
from app.schemas.order import CartItemOut


class CartService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_cart(self, user_id: int) -> dict:
        """查询购物车列表及金额汇总。"""
        items = self.db.query(Cart).filter(Cart.user_id == user_id).all()
        out_items: list[dict] = []
        total_amount = 0.0
        selected_count = 0
        for item in items:
            sku = self.db.query(ProductSku).filter(ProductSku.id == item.sku_id).first()
            if sku is None:
                continue
            product = self.db.query(Product).filter(Product.id == sku.product_id).first()
            subtotal = sku.price * item.quantity
            if item.selected:
                total_amount += subtotal
                selected_count += item.quantity
            out_items.append(CartItemOut(
                id=item.id, sku_id=item.sku_id, product_id=sku.product_id,
                product_name=product.name if product else "",
                sku_spec=sku.spec_json, main_image=product.main_image if product else None,
                price=sku.price, quantity=item.quantity, subtotal=round(subtotal, 2),
                selected=item.selected, stock=sku.stock,
            ).model_dump())
        return {
            "items": out_items,
            "total_amount": round(total_amount, 2),
            "selected_count": selected_count,
            "total_count": sum(i["quantity"] for i in out_items),
        }

    def add_item(self, user_id: int, sku_id: int, quantity: int) -> None:
        """加入购物车。"""
        sku = self.db.query(ProductSku).filter(ProductSku.id == sku_id).first()
        if sku is None:
            raise BizException(ErrorCode.SKU_NOT_FOUND, "SKU 不存在")
        if sku.status == 0:
            raise BizException(ErrorCode.SKU_OFFLINE, "该规格已下架")
        if quantity > sku.stock:
            raise BizException(ErrorCode.INVENTORY_INSUFFICIENT, "库存不足")
        existing = self.db.query(Cart).filter(
            Cart.user_id == user_id, Cart.sku_id == sku_id
        ).first()
        if existing:
            new_qty = existing.quantity + quantity
            if new_qty > sku.stock:
                raise BizException(ErrorCode.INVENTORY_INSUFFICIENT, "库存不足")
            existing.quantity = new_qty
        else:
            self.db.add(Cart(user_id=user_id, sku_id=sku_id, quantity=quantity))
        self.db.commit()

    def update_item(self, user_id: int, cart_id: int, quantity: int | None,
                    selected: bool | None) -> None:
        """修改购物车条目。"""
        item = self.db.query(Cart).filter(
            Cart.id == cart_id, Cart.user_id == user_id
        ).first()
        if item is None:
            raise BizException(ErrorCode.NOT_FOUND, "购物车条目不存在")
        if quantity is not None:
            sku = self.db.query(ProductSku).filter(ProductSku.id == item.sku_id).first()
            if sku and quantity > sku.stock:
                raise BizException(ErrorCode.INVENTORY_INSUFFICIENT, "库存不足")
            item.quantity = quantity
        if selected is not None:
            item.selected = selected
        self.db.commit()

    def remove_item(self, user_id: int, cart_id: int) -> None:
        item = self.db.query(Cart).filter(
            Cart.id == cart_id, Cart.user_id == user_id
        ).first()
        if item is None:
            raise BizException(ErrorCode.NOT_FOUND, "购物车条目不存在")
        self.db.delete(item)
        self.db.commit()

    def select_all(self, user_id: int, selected: bool) -> None:
        """全选/取消全选。"""
        self.db.query(Cart).filter(Cart.user_id == user_id).update({"selected": selected})
        self.db.commit()

    def clear(self, user_id: int) -> None:
        self.db.query(Cart).filter(Cart.user_id == user_id).delete()
        self.db.commit()

    def remove_by_ids(self, user_id: int, cart_ids: list[int]) -> None:
        """按 ID 批量删除（下单后清理）。"""
        self.db.query(Cart).filter(
            Cart.user_id == user_id, Cart.id.in_(cart_ids)
        ).delete(synchronize_session=False)
        self.db.commit()
