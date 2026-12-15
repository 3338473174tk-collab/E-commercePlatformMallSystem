"""分类服务。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.models import Category
from app.schemas.category import CategoryCreate, CategoryOut, CategoryUpdate


class CategoryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_tree(self, include_disabled: bool = False) -> list[CategoryOut]:
        """返回分类树。"""
        query = self.db.query(Category)
        if not include_disabled:
            query = query.filter(Category.status == 1)
        categories = query.order_by(Category.sort.asc(), Category.id.asc()).all()
        return self._build_tree(categories)

    def _build_tree(self, categories: list[Category]) -> list[CategoryOut]:
        node_map: dict[int, CategoryOut] = {}
        for c in categories:
            node_map[c.id] = CategoryOut(
                id=c.id, name=c.name, parent_id=c.parent_id,
                sort=c.sort, status=c.status, children=[],
            )
        roots: list[CategoryOut] = []
        for c in categories:
            node = node_map[c.id]
            if c.parent_id == 0:
                roots.append(node)
            else:
                parent = node_map.get(c.parent_id)
                if parent is not None:
                    parent.children.append(node)
                else:
                    roots.append(node)
        return roots

    def create(self, req: CategoryCreate) -> CategoryOut:
        cat = Category(**req.model_dump())
        self.db.add(cat)
        self.db.commit()
        self.db.refresh(cat)
        return CategoryOut.model_validate(cat)

    def update(self, category_id: int, req: CategoryUpdate) -> CategoryOut:
        cat = self.db.query(Category).filter(Category.id == category_id).first()
        if cat is None:
            raise BizException(ErrorCode.CATEGORY_NOT_FOUND, "分类不存在")
        data = req.model_dump(exclude_unset=True)
        for k, v in data.items():
            setattr(cat, k, v)
        self.db.commit()
        self.db.refresh(cat)
        return CategoryOut.model_validate(cat)

    def delete(self, category_id: int) -> None:
        cat = self.db.query(Category).filter(Category.id == category_id).first()
        if cat is None:
            raise BizException(ErrorCode.CATEGORY_NOT_FOUND, "分类不存在")
        # 检查是否有子分类
        if self.db.query(Category).filter(Category.parent_id == category_id).count() > 0:
            raise BizException(ErrorCode.CONFLICT, "存在子分类，无法删除")
        self.db.delete(cat)
        self.db.commit()
