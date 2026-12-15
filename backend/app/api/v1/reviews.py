"""评价 API 路由。"""
from __future__ import annotations

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.dependencies import CurrentUser, DBSession
from app.schemas.common import success
from app.services.review_service import ReviewService

router = APIRouter(prefix="/reviews", tags=["评价"])


class ReviewCreateRequest(BaseModel):
    order_id: int
    product_id: int
    rating: int = Field(..., ge=1, le=5)
    content: str = Field(default="", max_length=1000)
    images: str | None = None


@router.get("/product/{product_id}")
def list_reviews(product_id: int, db: DBSession,
                 page: int = Query(default=1, ge=1),
                 page_size: int = Query(default=10, ge=1, le=50)):
    svc = ReviewService(db)
    return success(svc.list_by_product(product_id, page, page_size))


@router.post("")
def create_review(req: ReviewCreateRequest, current_user: CurrentUser, db: DBSession):
    svc = ReviewService(db)
    review = svc.create(current_user.id, req.order_id, req.product_id,
                        req.rating, req.content, req.images)
    return success({"id": review.id}, "评价成功")
