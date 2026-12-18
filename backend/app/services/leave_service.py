"""Leave request and balance business logic."""

from datetime import date, datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.leave import LeaveBalance, LeaveRequest
from app.repositories.employee_repo import EmployeeRepository
from app.repositories.leave_repo import LeaveRepository
from app.schemas.leave import LeaveRequestCreate, LeaveReviewRequest
from app.utils.exceptions import AppException, ConflictError, NotFoundError


def calculate_business_days(start_date: date, end_date: date) -> float:
    """Count weekdays (Mon-Fri) between start_date and end_date inclusive."""
    if end_date < start_date:
        raise AppException("End date cannot precede start date.")
    days = 0
    cursor = start_date
    while cursor <= end_date:
        if cursor.weekday() < 5:
            days += 1
        cursor += timedelta(days=1)
    # Fallback to calendar days if leave falls purely on a weekend
    if days == 0:
        days = (end_date - start_date).days + 1
    return float(days)


class LeaveService:
    """Service layer for leave balance queries, applications, and approvals."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.leave_repo = LeaveRepository(db)
        self.emp_repo = EmployeeRepository(db)

    def get_balances(self, employee_id: int, year: Optional[int] = None) -> list[LeaveBalance]:
        if not self.emp_repo.get_by_id(employee_id):
            raise NotFoundError("Employee", employee_id)
        target_year = year or date.today().year
        balances = self.leave_repo.list_balances(employee_id=employee_id, year=target_year)
        if not balances:
            default = LeaveBalance(
                employee_id=employee_id,
                leave_type="annual",
                year=target_year,
                total_days=20.0,
                used_days=0.0,
            )
            self.leave_repo.save_balance(default)
            balances = [default]
        return balances

    def list_requests(
        self,
        employee_id: Optional[int] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[LeaveRequest]:
        return self.leave_repo.list_requests(
            employee_id=employee_id, status=status, skip=skip, limit=limit
        )

    def create_request(self, employee_id: int, payload: LeaveRequestCreate) -> LeaveRequest:
        if not self.emp_repo.get_by_id(employee_id):
            raise NotFoundError("Employee", employee_id)

        if self.leave_repo.has_overlapping_request(
            employee_id, payload.start_date, payload.end_date
        ):
            raise ConflictError("Overlapping leave request already exists for these dates.")

        days_count = calculate_business_days(payload.start_date, payload.end_date)
        year = payload.start_date.year
        balance = self.leave_repo.get_balance(employee_id, payload.leave_type, year)
        if balance is None:
            balance = LeaveBalance(
                employee_id=employee_id,
                leave_type=payload.leave_type,
                year=year,
                total_days=20.0 if payload.leave_type == "annual" else 10.0,
                used_days=0.0,
            )
            balance = self.leave_repo.save_balance(balance)

        if payload.leave_type != "unpaid" and balance.remaining_days < days_count:
            raise AppException(
                f"Insufficient {payload.leave_type} leave balance: "
                f"requested {days_count} days, remaining {balance.remaining_days} days."
            )

        leave_req = LeaveRequest(
            employee_id=employee_id,
            leave_type=payload.leave_type,
            start_date=payload.start_date,
            end_date=payload.end_date,
            days_count=days_count,
            reason=payload.reason,
            status="pending",
        )
        return self.leave_repo.create(leave_req)

    def review_request(
        self, request_id: int, reviewer_user_id: int, payload: LeaveReviewRequest
    ) -> LeaveRequest:
        leave_req = self.leave_repo.get_by_id(request_id)
        if not leave_req:
            raise NotFoundError("LeaveRequest", request_id)

        if leave_req.status != "pending":
            raise ConflictError(f"Leave request is already '{leave_req.status}'.")

        if payload.status == "approved":
            year = leave_req.start_date.year
            balance = self.leave_repo.get_balance(leave_req.employee_id, leave_req.leave_type, year)
            if balance is not None:
                if leave_req.leave_type != "unpaid" and balance.remaining_days < leave_req.days_count:
                    raise AppException("Employee no longer has sufficient leave balance.")
                balance.used_days += leave_req.days_count
                self.leave_repo.save_balance(balance)

        leave_req.status = payload.status
        leave_req.reviewed_by = reviewer_user_id
        leave_req.reviewer_comment = payload.comment
        leave_req.reviewed_at = datetime.now(timezone.utc)
        return self.leave_repo.update(leave_req)
