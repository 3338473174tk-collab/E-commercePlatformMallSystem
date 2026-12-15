"""购物车 API 路由（需登录）。"""
from __future__ import annotations

from fastapi import APIRouter

from app.dependencies import CurrentUser, DBSession
from app.schemas.common import success
from app.schemas.order import CartAddRequest, CartUpdateRequest
from app.services.cart_service import CartService

router = APIRouter(prefix="/cart", tags=["购物车"])


@router.get("")
def list_cart(current_user: CurrentUser, db: DBSession):
    """购物车列表。"""
    svc = CartService(db)
    return success(svc.list_cart(current_user.id))


@router.post("")
def add_to_cart(req: CartAddRequest, current_user: CurrentUser, db: DBSession):
    """加入购物车。"""
    svc = CartService(db)
    svc.add_item(current_user.id, req.sku_id, req.quantity)
    return success(message="已加入购物车")


@router.put("/{cart_id}")
def update_cart(cart_id: int, req: CartUpdateRequest, current_user: CurrentUser, db: DBSession):
    """修改购物车条目。"""
    svc = CartService(db)
    svc.update_item(current_user.id, cart_id, req.quantity, req.selected)
    return success(message="已更新")


@router.delete("/{cart_id}")
def remove_cart(cart_id: int, current_user: CurrentUser, db: DBSession):
    """删除购物车条目。"""
    svc = CartService(db)
    svc.remove_item(current_user.id, cart_id)
    return success(message="已删除")


@router.put("/select/all")
def select_all(selected: bool, current_user: CurrentUser, db: DBSession):
    """全选/取消全选。"""
    svc = CartService(db)
    svc.select_all(current_user.id, selected)
    return success(message="操作成功")


@router.delete("")
def clear_cart(current_user: CurrentUser, db: DBSession):
    """清空购物车。"""
    svc = CartService(db)
    svc.clear(current_user.id)
    return success(message="购物车已清空")
