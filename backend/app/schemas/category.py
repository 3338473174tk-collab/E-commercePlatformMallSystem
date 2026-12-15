"""分类相关 Schema。"""
from __future__ import annotations

from pydantic import BaseModel, Field


class CategoryBase(BaseModel):
    name: str = Field(..., max_length=100)
    parent_id: int = Field(default=0, ge=0)
    sort: int = Field(default=0)
    status: int = Field(default=1, ge=0, le=1)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: str | None = None
    parent_id: int | None = None
    sort: int | None = None
    status: int | None = None


class CategoryOut(BaseModel):
    id: int
    name: str
    parent_id: int
    sort: int
    status: int
    children: list["CategoryOut"] = Field(default_factory=list)

    class Config:
        from_attributes = True


CategoryOut.model_rebuild()
