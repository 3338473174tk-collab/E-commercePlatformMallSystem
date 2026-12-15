"""后台 Dashboard 服务：统计数据与图表。"""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    Category, Order, OrderItem, Product, ProductSku, SeckillActivity, User,
)
from app.models.order import (
    ORDER_STATUS_COMPLETED, ORDER_STATUS_PAID, ORDER_STATUS_PENDING_PAY,
    ORDER_STATUS_PENDING_SHIP,
)


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_stats(self) -> dict:
        """获取 Dashboard 统计概览。"""
        user_count = self.db.query(func.count(User.id)).scalar() or 0
        product_count = self.db.query(func.count(Product.id)).scalar() or 0
        sku_count = self.db.query(func.count(ProductSku.id)).scalar() or 0
        order_count = self.db.query(func.count(Order.id)).scalar() or 0

        today = datetime.utcnow().date()
        today_orders = self.db.query(func.count(Order.id)).filter(
            func.date(Order.created_at) == today
        ).scalar() or 0
        today_sales = self.db.query(func.coalesce(func.sum(Order.pay_amount), 0)).filter(
            func.date(Order.created_at) == today,
            Order.status.in_([ORDER_STATUS_PAID, ORDER_STATUS_COMPLETED]),
        ).scalar() or 0

        month_start = today.replace(day=1)
        month_sales = self.db.query(func.coalesce(func.sum(Order.pay_amount), 0)).filter(
            Order.created_at >= month_start,
            Order.status.in_([ORDER_STATUS_PAID, ORDER_STATUS_COMPLETED]),
        ).scalar() or 0

        pending_orders = self.db.query(func.count(Order.id)).filter(
            Order.status.in_([ORDER_STATUS_PENDING_PAY, ORDER_STATUS_PENDING_SHIP])
        ).scalar() or 0

        # 库存预警
        warning_count = self.db.query(func.count(ProductSku.id)).filter(
            ProductSku.stock <= ProductSku.warning_stock
        ).scalar() or 0

        # 秒杀活动数
        seckill_count = self.db.query(func.count(SeckillActivity.id)).scalar() or 0

        return {
            "user_count": user_count,
            "product_count": product_count,
            "sku_count": sku_count,
            "order_count": order_count,
            "today_orders": today_orders,
            "today_sales": round(float(today_sales), 2),
            "month_sales": round(float(month_sales), 2),
            "pending_orders": pending_orders,
            "warning_count": warning_count,
            "seckill_count": seckill_count,
        }

    def sales_trend(self, days: int = 7) -> dict:
        """最近 N 天销售额趋势。"""
        end = datetime.utcnow().date()
        start = end - timedelta(days=days - 1)
        rows = self.db.query(
            func.date(Order.created_at).label("date"),
            func.coalesce(func.sum(Order.pay_amount), 0).label("amount"),
        ).filter(
            Order.created_at >= datetime.combine(start, datetime.min.time()),
            Order.status.in_([ORDER_STATUS_PAID, ORDER_STATUS_COMPLETED]),
        ).group_by(func.date(Order.created_at)).all()
        data_map = {str(r.date): float(r.amount) for r in rows}
        dates = []
        amounts = []
        for i in range(days):
            d = (start + timedelta(days=i)).isoformat()
            dates.append(d)
            amounts.append(round(data_map.get(d, 0), 2))
        return {"dates": dates, "amounts": amounts}

    def top_products(self, limit: int = 10) -> dict:
        """商品销量 TOP10。"""
        rows = self.db.query(
            Product.name,
            func.coalesce(func.sum(OrderItem.quantity), 0).label("qty"),
        ).join(OrderItem, OrderItem.product_id == Product.id).join(
            Order, Order.id == OrderItem.order_id
        ).filter(
            Order.status.in_([ORDER_STATUS_PAID, ORDER_STATUS_COMPLETED])
        ).group_by(Product.id).order_by(func.sum(OrderItem.quantity).desc()).limit(limit).all()
        return {
            "names": [r.name for r in rows],
            "quantities": [int(r.qty) for r in rows],
        }

    def category_sales(self) -> dict:
        """分类销售额。"""
        rows = self.db.query(
            Category.name,
            func.coalesce(func.sum(OrderItem.subtotal), 0).label("amount"),
        ).join(Product, Product.category_id == Category.id).join(
            OrderItem, OrderItem.product_id == Product.id
        ).join(Order, Order.id == OrderItem.order_id).filter(
            Order.status.in_([ORDER_STATUS_PAID, ORDER_STATUS_COMPLETED])
        ).group_by(Category.id).all()
        return {
            "names": [r.name for r in rows],
            "amounts": [round(float(r.amount), 2) for r in rows],
        }

    def user_growth(self, days: int = 30) -> dict:
        """用户增长趋势。"""
        end = datetime.utcnow().date()
        start = end - timedelta(days=days - 1)
        rows = self.db.query(
            func.date(User.created_at).label("date"),
            func.count(User.id).label("cnt"),
        ).filter(User.created_at >= datetime.combine(start, datetime.min.time())).group_by(
            func.date(User.created_at)
        ).all()
        data_map = {str(r.date): int(r.cnt) for r in rows}
        dates = []
        counts = []
        cumulative = 0
        for i in range(days):
            d = (start + timedelta(days=i)).isoformat()
            dates.append(d)
            cumulative += data_map.get(d, 0)
            counts.append(cumulative)
        return {"dates": dates, "counts": counts}

    def order_status_distribution(self) -> dict:
        """订单状态分布。"""
        from app.models.order import ORDER_STATUS_MAP
        rows = self.db.query(Order.status, func.count(Order.id)).group_by(Order.status).all()
        data = {}
        for status, cnt in rows:
            data[ORDER_STATUS_MAP.get(status, "未知")] = int(cnt)
        return {"names": list(data.keys()), "counts": list(data.values())}
