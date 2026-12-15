"""后台 Dashboard API。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, DBSession, require_permission
from app.schemas.common import success
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", dependencies=[Depends(require_permission("dashboard:view"))])


@router.get("/stats")
def stats(current_user: CurrentUser, db: DBSession):
    svc = DashboardService(db)
    return success(svc.get_stats())


@router.get("/sales-trend")
def sales_trend(db: DBSession, days: int = 7):
    svc = DashboardService(db)
    return success(svc.sales_trend(days))


@router.get("/top-products")
def top_products(db: DBSession, limit: int = 10):
    svc = DashboardService(db)
    return success(svc.top_products(limit))


@router.get("/category-sales")
def category_sales(db: DBSession):
    svc = DashboardService(db)
    return success(svc.category_sales())


@router.get("/user-growth")
def user_growth(db: DBSession, days: int = 30):
    svc = DashboardService(db)
    return success(svc.user_growth(days))


@router.get("/order-status")
def order_status(db: DBSession):
    svc = DashboardService(db)
    return success(svc.order_status_distribution())
