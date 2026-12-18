"""Repository for HRPolicy documents."""

from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.hr_policy import HRPolicy
from app.repositories.base import BaseRepository


class PolicyRepository(BaseRepository[HRPolicy]):
    """Data access and keyword retrieval for HR policy documents."""

    def __init__(self, db: Session) -> None:
        super().__init__(HRPolicy, db)

    def get_by_slug(self, slug: str) -> Optional[HRPolicy]:
        stmt = select(HRPolicy).where(HRPolicy.slug == slug)
        return self.db.scalar(stmt)

    def list_active(self, category: Optional[str] = None) -> list[HRPolicy]:
        stmt = select(HRPolicy).where(HRPolicy.is_active.is_(True))
        if category:
            stmt = stmt.where(HRPolicy.category == category)
        return list(self.db.scalars(stmt.order_by(HRPolicy.title.asc())).all())

    def search_keyword(self, query: str) -> list[HRPolicy]:
        pattern = f"%{query.strip()}%"
        stmt = (
            select(HRPolicy)
            .where(HRPolicy.is_active.is_(True))
            .where(
                or_(
                    HRPolicy.title.ilike(pattern),
                    HRPolicy.summary.ilike(pattern),
                    HRPolicy.content.ilike(pattern),
                    HRPolicy.category.ilike(pattern),
                )
            )
        )
        return list(self.db.scalars(stmt).all())
