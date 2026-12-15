"""后台库存管理 API。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.dependencies import CurrentUser, DBSession, require_permission
from app.models import InventoryLog, Product, ProductSku
from app.schemas.common import page_result, success
from app.services.inventory_service import InventoryService

router = APIRouter(prefix="/inventory", dependencies=[Depends(require_permission("inventory:view"))])


class StockAdjustRequest(BaseModel):
    new_stock: int
    reason: str


@router.get("")
def list_inventory(db: DBSession, keyword: str | None = None,
                   page: int = Query(default=1, ge=1),
                   page_size: int = Query(default=10, ge=1, le=100)):
    query = db.query(ProductSku)
    if keyword:
        from sqlalchemy import or_
        like = f"%{keyword}%"
        query = query.join(Product).filter(or_(Product.name.like(like), ProductSku.sku_code.like(like)))
    total = query.count()
    skus = query.offset((page - 1) * page_size).limit(page_size).all()
    items = []
    for s in skus:
        product = db.query(Product).filter(Product.id == s.product_id).first()
        items.append({
            "sku_id": s.id, "sku_code": s.sku_code,
            "product_name": product.name if product else "",
            "stock": s.stock, "locked_stock": s.locked_stock,
            "sold_count": s.sold_count, "warning_stock": s.warning_stock,
            "status": "库存不足" if s.stock <= s.warning_stock else "正常",
        })
    return success(page_result(items, total, page, page_size))


@router.get("/warning")
def warning_list(db: DBSession):
    svc = InventoryService(db)
    return success(svc.get_warning_list())


@router.post("/{sku_id}/adjust", dependencies=[Depends(require_permission("inventory:edit"))])
def adjust_stock(sku_id: int, req: StockAdjustRequest, current_user: CurrentUser, db: DBSession):
    svc = InventoryService(db)
    svc.adjust(sku_id, req.new_stock, current_user.id, req.reason)
    return success(message="库存已调整")


@router.get("/logs")
def inventory_logs(db: DBSession, sku_id: int | None = None,
                   page: int = Query(default=1, ge=1),
                   page_size: int = Query(default=20, ge=1, le=100)):
    query = db.query(InventoryLog)
    if sku_id:
        query = query.filter(InventoryLog.sku_id == sku_id)
    total = query.count()
    logs = query.order_by(InventoryLog.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = [{
        "id": l.id, "sku_id": l.sku_id, "type": l.type, "quantity": l.quantity,
        "before_stock": l.before_stock, "after_stock": l.after_stock,
        "reason": l.reason, "operator_id": l.operator_id,
        "created_at": l.created_at.isoformat() if l.created_at else None,
    } for l in logs]
    return success(page_result(items, total, page, page_size))
