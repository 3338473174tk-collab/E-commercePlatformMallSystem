"""后台评价管理 API。

注意：本 router 挂载在 admin_router(prefix="/admin") 之下，
因此路径只需写 /reviews，不要再重复 /admin 前缀。
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.dependencies import DBSession, require_permission
from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.models import Product, Review, User
from app.schemas.common import page_result, success

router = APIRouter(prefix="/reviews", tags=["管理后台-评价"])


@router.get("", dependencies=[Depends(require_permission("product:view"))])
def list_reviews(db: DBSession, page: int = Query(default=1, ge=1),
                 page_size: int = Query(default=10, ge=1, le=100),
                 status: int | None = Query(default=None),
                 keyword: str | None = Query(default=None)):
    """评价列表：支持按状态筛选，联查用户名与商品名。"""
    query = db.query(Review)
    if status is not None:
        query = query.filter(Review.status == status)

    # 先分页查评价，再批量补用户名/商品名（避免逐条查询）
    total = query.count()
    reviews = (
        query.order_by(Review.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    user_ids = {r.user_id for r in reviews}
    product_ids = {r.product_id for r in reviews}
    user_map = {
        u.id: u.username
        for u in db.query(User).filter(User.id.in_(user_ids)).all()
    } if user_ids else {}
    product_map = {
        p.id: p.name
        for p in db.query(Product).filter(Product.id.in_(product_ids)).all()
    } if product_ids else {}

    items = [{
        "id": r.id,
        "user_id": r.user_id,
        "username": user_map.get(r.user_id, f"用户{r.user_id}"),
        "product_id": r.product_id,
        "product_name": product_map.get(r.product_id, f"商品{r.product_id}"),
        "rating": r.rating,
        "content": r.content,
        "status": r.status,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    } for r in reviews]
    return success(page_result(items, total, page, page_size))


@router.put("/{review_id}/status", dependencies=[Depends(require_permission("product:edit"))])
def update_review_status(review_id: int, status: int, db: DBSession):
    """审核评价：1=通过 0=隐藏 2=拒绝。"""
    review = db.query(Review).filter(Review.id == review_id).first()
    if review is None:
        raise BizException(ErrorCode.NOT_FOUND, "评价不存在")
    review.status = status
    db.commit()
    return success(message="状态已更新")
