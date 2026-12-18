"""Repository for LeaveRequest and LeaveBalance models."""

from datetime import date
from typing import Optional

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, joinedload

from app.models.leave import LeaveBalance, LeaveRequest
from app.repositories.base import BaseRepository


class LeaveRepository(BaseRepository[LeaveRequest]):
    """Data access for leave requests and annual leave balances."""

    def __init__(self, db: Session) -> None:
        super().__init__(LeaveRequest, db)

    def list_requests(
        self,
        employee_id: Optional[int] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[LeaveRequest]:
        stmt = select(LeaveRequest).options(joinedload(LeaveRequest.employee))
        if employee_id is not None:
            stmt = stmt.where(LeaveRequest.employee_id == employee_id)
        if status:
            stmt = stmt.where(LeaveRequest.status == status)
        stmt = stmt.order_by(LeaveRequest.created_at.desc()).offset(skip).limit(limit)
        return list(self.db.scalars(stmt).all())

    def has_overlapping_request(
        self, employee_id: int, start_date: date, end_date: date
    ) -> bool:
        stmt = select(LeaveRequest).where(
            and_(
                LeaveRequest.employee_id == employee_id,
                LeaveRequest.status.in_(["pending", "approved"]),
                LeaveRequest.start_date <= end_date,
                LeaveRequest.end_date >= start_date,
            )
        )
        return self.db.scalar(stmt) is not None

    def get_balance(
        self, employee_id: int, leave_type: str, year: int
    ) -> Optional[LeaveBalance]:
        stmt = select(LeaveBalance).where(
            and_(
                LeaveBalance.employee_id == employee_id,
                LeaveBalance.leave_type == leave_type,
                LeaveBalance.year == year,
            )
        )
        return self.db.scalar(stmt)

    def list_balances(self, employee_id: int, year: Optional[int] = None) -> list[LeaveBalance]:
        stmt = select(LeaveBalance).where(LeaveBalance.employee_id == employee_id)
        if year is not None:
            stmt = stmt.where(LeaveBalance.year == year)
        return list(self.db.scalars(stmt).all())

    def save_balance(self, balance: LeaveBalance) -> LeaveBalance:
        self.db.add(balance)
        self.db.commit()
        self.db.refresh(balance)
        return balance
