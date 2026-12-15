"""收货地址 API 路由（需登录）。"""
from __future__ import annotations

from fastapi import APIRouter

from app.dependencies import CurrentUser, DBSession
from app.schemas.common import success
from app.schemas.order import AddressCreate, AddressUpdate
from app.services.address_service import AddressService

router = APIRouter(prefix="/addresses", tags=["收货地址"])


@router.get("")
def list_addresses(current_user: CurrentUser, db: DBSession):
    svc = AddressService(db)
    return success([a.model_dump() for a in svc.list(current_user.id)])


@router.post("")
def create_address(req: AddressCreate, current_user: CurrentUser, db: DBSession):
    svc = AddressService(db)
    return success(svc.create(current_user.id, req).model_dump(), "地址添加成功")


@router.put("/{address_id}")
def update_address(address_id: int, req: AddressUpdate, current_user: CurrentUser, db: DBSession):
    svc = AddressService(db)
    return success(svc.update(current_user.id, address_id, req).model_dump(), "地址已更新")


@router.delete("/{address_id}")
def delete_address(address_id: int, current_user: CurrentUser, db: DBSession):
    svc = AddressService(db)
    svc.delete(current_user.id, address_id)
    return success(message="地址已删除")


@router.post("/{address_id}/default")
def set_default(address_id: int, current_user: CurrentUser, db: DBSession):
    svc = AddressService(db)
    svc.set_default(current_user.id, address_id)
    return success(message="已设为默认地址")
