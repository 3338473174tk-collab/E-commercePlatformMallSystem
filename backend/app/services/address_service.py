"""收货地址服务。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.models import Address
from app.schemas.order import AddressCreate, AddressOut, AddressUpdate


class AddressService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self, user_id: int) -> list[AddressOut]:
        addrs = self.db.query(Address).filter(Address.user_id == user_id).order_by(
            Address.is_default.desc(), Address.id.desc()
        ).all()
        return [AddressOut.model_validate(a) for a in addrs]

    def create(self, user_id: int, req: AddressCreate) -> AddressOut:
        # 若设为默认，取消其他默认
        if req.is_default:
            self.db.query(Address).filter(Address.user_id == user_id).update({"is_default": False})
        addr = Address(user_id=user_id, **req.model_dump())
        self.db.add(addr)
        self.db.commit()
        self.db.refresh(addr)
        return AddressOut.model_validate(addr)

    def update(self, user_id: int, address_id: int, req: AddressUpdate) -> AddressOut:
        addr = self.db.query(Address).filter(
            Address.id == address_id, Address.user_id == user_id
        ).first()
        if addr is None:
            raise BizException(ErrorCode.ADDRESS_NOT_FOUND, "地址不存在")
        data = req.model_dump(exclude_unset=True)
        if data.get("is_default"):
            self.db.query(Address).filter(
                Address.user_id == user_id, Address.id != address_id
            ).update({"is_default": False})
        for k, v in data.items():
            setattr(addr, k, v)
        self.db.commit()
        self.db.refresh(addr)
        return AddressOut.model_validate(addr)

    def delete(self, user_id: int, address_id: int) -> None:
        addr = self.db.query(Address).filter(
            Address.id == address_id, Address.user_id == user_id
        ).first()
        if addr is None:
            raise BizException(ErrorCode.ADDRESS_NOT_FOUND, "地址不存在")
        self.db.delete(addr)
        self.db.commit()

    def set_default(self, user_id: int, address_id: int) -> None:
        addr = self.db.query(Address).filter(
            Address.id == address_id, Address.user_id == user_id
        ).first()
        if addr is None:
            raise BizException(ErrorCode.ADDRESS_NOT_FOUND, "地址不存在")
        self.db.query(Address).filter(Address.user_id == user_id).update({"is_default": False})
        addr.is_default = True
        self.db.commit()
