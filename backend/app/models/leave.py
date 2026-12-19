"""LeaveRequest, LeaveBalance, and immutable LeaveTransaction ORM models."""

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.employee import Employee


class LeaveBalance(Base):
    """Single-row per-employee leave balance tracking CASUAL, SICK, and EARNED buckets."""

    __tablename__ = "leave_balances"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    employee_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("employees.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    casual_total: Mapped[int] = mapped_column(Integer, nullable=False, default=12)
    casual_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sick_total: Mapped[int] = mapped_column(Integer, nullable=False, default=8)
    sick_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    earned_total: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    earned_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    year: Mapped[int] = mapped_column(Integer, nullable=False, default=lambda: date.today().year)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    employee: Mapped["Employee"] = relationship("Employee", back_populates="leave_balance")

    def remaining(self, leave_type: str) -> int:
        key = leave_type.upper()
        if key == "CASUAL":
            return max(0, self.casual_total - self.casual_used)
        if key == "SICK":
            return max(0, self.sick_total - self.sick_used)
        if key == "EARNED":
            return max(0, self.earned_total - self.earned_used)
        raise ValueError(f"Unsupported leave_type: {leave_type}")


class LeaveRequest(Base):
    """Employee leave application."""

    __tablename__ = "leave_requests"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    employee_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    leave_type: Mapped[str] = mapped_column(String(24), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    days: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PENDING", index=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_by: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    employee: Mapped["Employee"] = relationship(
        "Employee", back_populates="leave_requests", foreign_keys=[employee_id]
    )
    transactions: Mapped[list["LeaveTransaction"]] = relationship(
        "LeaveTransaction", back_populates="leave_request", cascade="all, delete-orphan"
    )


class LeaveTransaction(Base):
    """Immutable state-transition ledger for leave requests."""

    __tablename__ = "leave_transactions"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    leave_request_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leave_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    old_status: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    new_status: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    leave_request: Mapped["LeaveRequest"] = relationship(
        "LeaveRequest", back_populates="transactions"
    )
