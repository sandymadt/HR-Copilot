"""Async repository for LeaveRequest, LeaveBalance, and LeaveTransaction."""

from datetime import date
from typing import Optional
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.leave import LeaveBalance, LeaveRequest, LeaveTransaction
from app.repositories.base import BaseRepository


class LeaveRepository(BaseRepository[LeaveRequest]):
    """Data access for leave applications, balances, and audit ledger."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(LeaveRequest, db)

    async def get_with_employee(self, leave_id: UUID) -> Optional[LeaveRequest]:
        stmt = (
            select(LeaveRequest)
            .options(selectinload(LeaveRequest.employee))
            .where(LeaveRequest.id == leave_id)
        )
        return await self.db.scalar(stmt)

    async def list_requests(
        self,
        *,
        employee_id: Optional[UUID] = None,
        status: Optional[str] = None,
        limit: int = 50,
    ) -> list[LeaveRequest]:
        stmt = select(LeaveRequest).options(selectinload(LeaveRequest.employee))
        if employee_id is not None:
            stmt = stmt.where(LeaveRequest.employee_id == employee_id)
        if status:
            stmt = stmt.where(LeaveRequest.status == status.strip().upper())
        stmt = stmt.order_by(LeaveRequest.created_at.desc()).limit(limit)
        result = await self.db.scalars(stmt)
        return list(result.all())

    async def has_overlapping_request(
        self,
        *,
        employee_id: UUID,
        leave_type: str,
        start_date: date,
        end_date: date,
    ) -> bool:
        """Check whether an active (PENDING or APPROVED) same-type request overlaps."""
        stmt = select(LeaveRequest.id).where(
            and_(
                LeaveRequest.employee_id == employee_id,
                LeaveRequest.leave_type == leave_type.upper(),
                LeaveRequest.status.in_(["PENDING", "APPROVED"]),
                LeaveRequest.start_date <= end_date,
                LeaveRequest.end_date >= start_date,
            )
        )
        return (await self.db.scalar(stmt)) is not None

    async def get_balance(self, employee_id: UUID) -> Optional[LeaveBalance]:
        stmt = select(LeaveBalance).where(LeaveBalance.employee_id == employee_id)
        return await self.db.scalar(stmt)

    async def save_balance(self, balance: LeaveBalance) -> LeaveBalance:
        self.db.add(balance)
        await self.db.flush()
        await self.db.refresh(balance)
        return balance

    async def add_transaction(self, txn: LeaveTransaction) -> LeaveTransaction:
        self.db.add(txn)
        await self.db.flush()
        await self.db.refresh(txn)
        return txn
