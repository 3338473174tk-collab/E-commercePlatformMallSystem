"""秒杀 API 路由。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Request

from app.dependencies import CurrentUser, DBSession, get_client_ip
from app.schemas.common import success
from app.services.seckill_service import SeckillService

router = APIRouter(prefix="/seckill", tags=["秒杀"])


@router.get("/activities")
def list_activities(db: DBSession):
    """秒杀活动列表（公开）。"""
    svc = SeckillService(db)
    return success(svc.list_activities())


@router.get("/{activity_id}")
def activity_detail(activity_id: int, db: DBSession):
    """秒杀活动详情（公开）。"""
    svc = SeckillService(db)
    return success(svc.get_activity(activity_id))


@router.post("/{activity_id}/buy")
def seckill_buy(activity_id: int, sku_id: int, current_user: CurrentUser,
                db: DBSession, request: Request):
    """秒杀购买（需登录）。"""
    svc = SeckillService(db)
    result = svc.buy(current_user.id, activity_id, sku_id, get_client_ip(request))
    return success(result, result.get("message", "秒杀成功"))
