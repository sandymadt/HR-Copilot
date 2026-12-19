"""Async repository for HRPolicy and PolicyChunk."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.hr_policy import HRPolicy, PolicyChunk
from app.repositories.base import BaseRepository


class PolicyRepository(BaseRepository[HRPolicy]):
    """Data access for policy documents and vector/JSONB chunks."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(HRPolicy, db)

    async def list_policies(self) -> list[HRPolicy]:
        stmt = select(HRPolicy).order_by(HRPolicy.created_at.desc())
        result = await self.db.scalars(stmt)
        return list(result.all())

    async def list_all_chunks(self) -> list[PolicyChunk]:
        stmt = select(PolicyChunk).options(selectinload(PolicyChunk.policy))
        result = await self.db.scalars(stmt)
        return list(result.all())
