"""商品评价服务与 API。"""
from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.models import Order, OrderItem, Review, User
from app.models.order import ORDER_STATUS_COMPLETED
from app.schemas.common import page_result


class ReviewService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_product(self, product_id: int, page: int, page_size: int) -> dict:
        query = self.db.query(Review).filter(
            Review.product_id == product_id, Review.status == 1
        ).order_by(Review.id.desc())
        total = query.count()
        reviews = query.offset((page - 1) * page_size).limit(page_size).all()

        # 批量补用户名，避免逐条查询
        user_ids = {r.user_id for r in reviews}
        user_map = {
            u.id: u.username
            for u in self.db.query(User).filter(User.id.in_(user_ids)).all()
        } if user_ids else {}

        items = [{
            "id": r.id, "user_id": r.user_id,
            "username": user_map.get(r.user_id, f"用户{r.user_id}"),
            "rating": r.rating,
            "content": r.content, "images": r.images,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        } for r in reviews]

        # 评分汇总：平均分 + 评价总数（基于全部已显示评价，而非当前页）
        avg = self.db.query(func.avg(Review.rating)).filter(
            Review.product_id == product_id, Review.status == 1
        ).scalar()
        avg_rating = round(float(avg), 1) if avg is not None else 0.0
        result = page_result(items, total, page, page_size)
        result["summary"] = {"avg_rating": avg_rating, "total": total}
        return result

    def create(self, user_id: int, order_id: int, product_id: int,
               rating: int, content: str, images: str | None) -> Review:
        # 校验订单属于用户且已完成
        order = self.db.query(Order).filter(
            Order.id == order_id, Order.user_id == user_id
        ).first()
        if order is None:
            raise BizException(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
        if order.status != ORDER_STATUS_COMPLETED:
            raise BizException(ErrorCode.ORDER_STATUS_ERROR, "仅已完成订单可评价")
        # 校验商品在订单中
        order_item = self.db.query(OrderItem).filter(
            OrderItem.order_id == order_id, OrderItem.product_id == product_id
        ).first()
        if order_item is None:
            raise BizException(ErrorCode.PARAM_ERROR, "该订单不含此商品")
        review = Review(
            user_id=user_id, product_id=product_id, order_id=order_id,
            rating=rating, content=content, images=images, status=1,
        )
        self.db.add(review)
        self.db.commit()
        self.db.refresh(review)
        return review
