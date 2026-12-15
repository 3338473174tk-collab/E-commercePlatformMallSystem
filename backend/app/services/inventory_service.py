"""库存服务：原子扣减、锁定、释放、入库出库、流水。"""
from __future__ import annotations

import logging

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.models import InventoryLog, ProductSku

logger = logging.getLogger(__name__)


class InventoryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def deduct_stock(self, sku_id: int, quantity: int, operator_id: int | None = None,
                     reason: str = "订单扣减") -> None:
        """原子扣减可用库存，防止超卖。

        使用 `UPDATE ... WHERE stock >= qty`，根据 affected rows 判断是否成功。
        """
        if quantity <= 0:
            raise BizException(ErrorCode.PARAM_ERROR, "数量必须大于0")
        # 原子扣减
        result = self.db.execute(
            text(
                "UPDATE product_skus SET stock = stock - :qty, sold_count = sold_count + :qty "
                "WHERE id = :sku_id AND stock >= :qty"
            ),
            {"qty": quantity, "sku_id": sku_id},
        )
        self.db.flush()
        if result.rowcount == 0:
            raise BizException(ErrorCode.INVENTORY_INSUFFICIENT, "库存不足")
        sku = self.db.query(ProductSku).filter(ProductSku.id == sku_id).first()
        # 记录流水
        self._add_log(sku_id, "sold", -quantity, sku.stock + quantity, sku.stock, reason, operator_id)

    def lock_stock(self, sku_id: int, quantity: int, reason: str = "锁定库存") -> None:
        """锁定库存：可用 -> 锁定。"""
        if quantity <= 0:
            raise BizException(ErrorCode.PARAM_ERROR, "数量必须大于0")
        result = self.db.execute(
            text(
                "UPDATE product_skus SET stock = stock - :qty, locked_stock = locked_stock + :qty "
                "WHERE id = :sku_id AND stock >= :qty"
            ),
            {"qty": quantity, "sku_id": sku_id},
        )
        self.db.flush()
        if result.rowcount == 0:
            raise BizException(ErrorCode.INVENTORY_INSUFFICIENT, "库存不足")

    def release_stock(self, sku_id: int, quantity: int, reason: str = "释放库存") -> None:
        """释放锁定库存：锁定 -> 可用。"""
        self.db.execute(
            text(
                "UPDATE product_skus SET stock = stock + :qty, locked_stock = locked_stock - :qty "
                "WHERE id = :sku_id AND locked_stock >= :qty"
            ),
            {"qty": quantity, "sku_id": sku_id},
        )
        self.db.flush()

    def restock(self, sku_id: int, quantity: int, operator_id: int, reason: str = "入库") -> None:
        """入库：增加可用库存。"""
        sku = self.db.query(ProductSku).filter(ProductSku.id == sku_id).first()
        if sku is None:
            raise BizException(ErrorCode.SKU_NOT_FOUND, "SKU 不存在")
        before = sku.stock
        sku.stock += quantity
        self._add_log(sku_id, "in", quantity, before, sku.stock, reason, operator_id)
        self.db.commit()

    def adjust(self, sku_id: int, new_stock: int, operator_id: int, reason: str = "库存调整") -> None:
        """手动调整库存到指定值。"""
        sku = self.db.query(ProductSku).filter(ProductSku.id == sku_id).first()
        if sku is None:
            raise BizException(ErrorCode.SKU_NOT_FOUND, "SKU 不存在")
        before = sku.stock
        diff = new_stock - before
        sku.stock = new_stock
        self._add_log(sku_id, "adjust", diff, before, new_stock, reason, operator_id)
        self.db.commit()

    def get_warning_list(self) -> list[dict]:
        """获取库存预警列表（available <= warning）。"""
        skus = self.db.query(ProductSku).filter(ProductSku.stock <= ProductSku.warning_stock).all()
        from app.models import Product
        result = []
        for s in skus:
            product = self.db.query(Product).filter(Product.id == s.product_id).first()
            result.append({
                "sku_id": s.id,
                "sku_code": s.sku_code,
                "product_name": product.name if product else "",
                "stock": s.stock,
                "warning_stock": s.warning_stock,
                "status": "库存不足" if s.stock <= 0 else "库存偏低",
            })
        return result

    def _add_log(self, sku_id: int, type_: str, quantity: int, before: int,
                 after: int, reason: str, operator_id: int | None) -> None:
        self.db.add(InventoryLog(
            sku_id=sku_id, type=type_, quantity=quantity,
            before_stock=before, after_stock=after, reason=reason,
            operator_id=operator_id,
        ))
