"""后台秒杀管理 API。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.dependencies import DBSession, require_permission
from app.schemas.common import success
from app.services.seckill_service import SeckillService

router = APIRouter(prefix="/seckill", dependencies=[Depends(require_permission("seckill:manage"))])


class ActivityCreateRequest(BaseModel):
    name: str
    start_time: datetime
    end_time: datetime


class ItemAddRequest(BaseModel):
    sku_id: int
    seckill_price: float
    stock: int
    limit_per_user: int = 1
    product_id: int | None = None  # 可选：不传时后端按 sku_id 自动推导


class ItemUpdateRequest(BaseModel):
    seckill_price: float | None = None
    stock: int | None = None
    limit_per_user: int | None = None


@router.get("/activities")
def list_activities(db: DBSession):
    svc = SeckillService(db)
    return success(svc.list_activities())


@router.post("/activities")
def create_activity(req: ActivityCreateRequest, db: DBSession):
    svc = SeckillService(db)
    activity = svc.create_activity(req.name, req.start_time, req.end_time)
    return success({"id": activity.id, "name": activity.name}, "活动创建成功")


@router.post("/activities/{activity_id}/items")
def add_item(activity_id: int, req: ItemAddRequest, db: DBSession):
    svc = SeckillService(db)
    item = svc.add_item(activity_id, req.sku_id,
                        req.seckill_price, req.stock, req.limit_per_user,
                        product_id=req.product_id)
    return success({"id": item.id}, "秒杀商品添加成功")


@router.put("/activities/{activity_id}/status")
def toggle_activity(activity_id: int, status: int, db: DBSession):
    svc = SeckillService(db)
    svc.toggle_activity(activity_id, status)
    return success(message="状态已更新")


@router.put("/items/{item_id}")
def update_item(item_id: int, req: ItemUpdateRequest, db: DBSession):
    svc = SeckillService(db)
    svc.update_item(
        item_id,
        seckill_price=req.seckill_price,
        stock=req.stock,
        limit_per_user=req.limit_per_user,
    )
    return success(message="秒杀商品已更新")


@router.delete("/items/{item_id}")
def delete_item(item_id: int, db: DBSession):
    svc = SeckillService(db)
    svc.delete_item(item_id)
    return success(message="秒杀商品已删除")
