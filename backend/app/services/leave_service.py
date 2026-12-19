"""Async Leave business service enforcing all HR leave rules.

Mentor note:
Yearly leave balance resets are modeled via `reset_annual_balances()`, which
resets used counters and rolls over up to 5 unused EARNED days into the new year.
"""

from datetime import date
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import Employee
from app.models.leave import LeaveBalance, LeaveRequest, LeaveTransaction
from app.models.user import User
from app.repositories.employee_repo import EmployeeRepository
from app.repositories.leave_repo import LeaveRepository
from app.schemas.leave import LeaveApplyRequest, LeaveBalanceOut, LeaveOut
from app.security.audit import log_audit
from app.utils.exceptions import BusinessRuleError, NotFoundError, UnauthorizedActionError

APPROVER_ROLES = {"HR_MANAGER", "ADMIN"}


def to_leave_out(req: LeaveRequest) -> LeaveOut:
    return LeaveOut(
        id=req.id,
        employee_id=req.employee_id,
        emp_id=req.employee.emp_id if req.employee else None,
        employee_name=req.employee.full_name if req.employee else None,
        leave_type=req.leave_type,
        start_date=req.start_date,
        end_date=req.end_date,
        days=req.days,
        status=req.status,
        reason=req.reason,
        approved_by=req.approved_by,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )


def to_balance_out(balance: LeaveBalance, emp_id: str) -> LeaveBalanceOut:
    return LeaveBalanceOut(
        employee_id=balance.employee_id,
        emp_id=emp_id,
        year=balance.year,
        casual_total=balance.casual_total,
        casual_used=balance.casual_used,
        casual_remaining=balance.remaining("CASUAL"),
        sick_total=balance.sick_total,
        sick_used=balance.sick_used,
        sick_remaining=balance.remaining("SICK"),
        earned_total=balance.earned_total,
        earned_used=balance.earned_used,
        earned_remaining=balance.remaining("EARNED"),
    )


class LeaveService:
    """Business logic for leave applications, balances, approvals, and cancellations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.leave_repo = LeaveRepository(db)
        self.emp_repo = EmployeeRepository(db)

    async def _resolve_employee(self, identifier: str) -> Employee:
        clean = identifier.strip()
        try:
            emp_uuid = UUID(clean)
            emp = await self.emp_repo.get_by_id(emp_uuid)
        except ValueError:
            emp = await self.emp_repo.get_by_emp_id(clean)
        if not emp:
            raise NotFoundError(f"Employee '{identifier}' not found.")
        return emp

    async def _ensure_balance(self, employee: Employee) -> LeaveBalance:
        bal = await self.leave_repo.get_balance(employee.id)
        if bal is None:
            bal = LeaveBalance(
                employee_id=employee.id,
                casual_total=12,
                casual_used=0,
                sick_total=8,
                sick_used=0,
                earned_total=15,
                earned_used=0,
                year=date.today().year,
            )
            bal = await self.leave_repo.save_balance(bal)
        return bal

    async def get_leave_balance(self, employee_identifier: str) -> LeaveBalanceOut:
        emp = await self._resolve_employee(employee_identifier)
        bal = await self._ensure_balance(emp)
        return to_balance_out(bal, emp.emp_id)

    async def list_leaves(
        self,
        *,
        status: Optional[str] = None,
        employee_id: Optional[str] = None,
        limit: int = 50,
    ) -> list[LeaveOut]:
        emp_uuid: Optional[UUID] = None
        if employee_id:
            emp = await self._resolve_employee(employee_id)
            emp_uuid = emp.id
        reqs = await self.leave_repo.list_requests(
            employee_id=emp_uuid, status=status, limit=limit
        )
        return [to_leave_out(r) for r in reqs]

    async def get_leave_history(self, employee_identifier: str, limit: int = 20) -> list[LeaveOut]:
        return await self.list_leaves(employee_id=employee_identifier, limit=limit)

    async def get_pending_leaves(self) -> list[LeaveOut]:
        return await self.list_leaves(status="PENDING", limit=100)

    async def apply_leave(
        self,
        payload: LeaveApplyRequest,
        actor_user_id: Optional[UUID] = None,
    ) -> LeaveOut:
        if payload.end_date < payload.start_date:
            raise BusinessRuleError("start_date must be on or before end_date.")

        emp = await self._resolve_employee(payload.employee_id)
        if emp.status == "TERMINATED":
            raise BusinessRuleError("Terminated employees cannot apply for leave.")

        days = (payload.end_date - payload.start_date).days + 1
        leave_type = payload.leave_type.upper()

        # Check overlap with active same-type requests
        if await self.leave_repo.has_overlapping_request(
            employee_id=emp.id,
            leave_type=leave_type,
            start_date=payload.start_date,
            end_date=payload.end_date,
        ):
            raise BusinessRuleError(
                f"Overlapping {leave_type} leave request already exists for these dates."
            )

        bal = await self._ensure_balance(emp)
        remaining = bal.remaining(leave_type)
        if days > remaining:
            raise BusinessRuleError(
                f"Insufficient {leave_type} leave balance: requested {days} day(s), remaining {remaining}."
            )

        leave_req = LeaveRequest(
            employee_id=emp.id,
            leave_type=leave_type,
            start_date=payload.start_date,
            end_date=payload.end_date,
            days=days,
            status="PENDING",
            reason=payload.reason,
        )
        saved = await self.leave_repo.save(leave_req)
        await self.leave_repo.add_transaction(
            LeaveTransaction(
                leave_request_id=saved.id,
                old_status=None,
                new_status="PENDING",
                actor_id=emp.id,
                note=payload.reason or "Leave applied",
            )
        )
        await log_audit(
            self.db,
            actor_id=actor_user_id,
            action="leave.apply",
            entity_type="leave_request",
            entity_id=str(saved.id),
            details={"emp_id": emp.emp_id, "leave_type": leave_type, "days": days},
        )
        await self.db.commit()
        loaded = await self.leave_repo.get_with_employee(saved.id)
        return to_leave_out(loaded or saved)

    async def _validate_approver(
        self,
        approver_identifier: Optional[str],
        actor_user: Optional[User],
    ) -> tuple[Optional[Employee], Optional[UUID]]:
        """Enforce HR_MANAGER or ADMIN authority (defense-in-depth)."""
        if actor_user is not None:
            if actor_user.role not in APPROVER_ROLES:
                raise UnauthorizedActionError("Only HR_MANAGER or ADMIN can approve/reject leaves.")

        approver_emp: Optional[Employee] = None
        if approver_identifier:
            approver_emp = await self._resolve_employee(approver_identifier)
            if approver_emp.user_id:
                linked_user = await self.db.get(User, approver_emp.user_id)
                if linked_user and linked_user.role not in APPROVER_ROLES:
                    raise UnauthorizedActionError(
                        "Approver's linked user role must be HR_MANAGER or ADMIN."
                    )
        elif actor_user is not None:
            approver_emp = await self.emp_repo.get_by_user_id(actor_user.id)

        audit_actor = actor_user.id if actor_user else (approver_emp.user_id if approver_emp else None)
        return approver_emp, audit_actor

    async def approve_leave(
        self,
        leave_id: UUID,
        *,
        approver_id: Optional[str] = None,
        actor_user: Optional[User] = None,
        note: Optional[str] = None,
    ) -> LeaveOut:
        leave_req = await self.leave_repo.get_with_employee(leave_id)
        if not leave_req:
            raise NotFoundError(f"LeaveRequest '{leave_id}' not found.")

        approver_emp, audit_actor = await self._validate_approver(approver_id, actor_user)

        if leave_req.status != "PENDING":
            raise BusinessRuleError(f"Cannot approve leave request in '{leave_req.status}' status.")

        bal = await self._ensure_balance(leave_req.employee)
        if leave_req.days > bal.remaining(leave_req.leave_type):
            raise BusinessRuleError("Employee no longer has sufficient balance for this leave.")

        # Deduct balance
        ltype = leave_req.leave_type.upper()
        if ltype == "CASUAL":
            bal.casual_used += leave_req.days
        elif ltype == "SICK":
            bal.sick_used += leave_req.days
        elif ltype == "EARNED":
            bal.earned_used += leave_req.days
        await self.leave_repo.save_balance(bal)

        old_status = leave_req.status
        leave_req.status = "APPROVED"
        leave_req.approved_by = approver_emp.id if approver_emp else None
        await self.leave_repo.save(leave_req)

        await self.leave_repo.add_transaction(
            LeaveTransaction(
                leave_request_id=leave_req.id,
                old_status=old_status,
                new_status="APPROVED",
                actor_id=approver_emp.id if approver_emp else None,
                note=note or "Approved",
            )
        )
        await log_audit(
            self.db,
            actor_id=audit_actor,
            action="leave.approve",
            entity_type="leave_request",
            entity_id=str(leave_req.id),
            details={"days": leave_req.days, "leave_type": leave_req.leave_type},
        )
        await self.db.commit()
        loaded = await self.leave_repo.get_with_employee(leave_req.id)
        return to_leave_out(loaded or leave_req)

    async def reject_leave(
        self,
        leave_id: UUID,
        *,
        approver_id: Optional[str] = None,
        actor_user: Optional[User] = None,
        note: Optional[str] = None,
    ) -> LeaveOut:
        leave_req = await self.leave_repo.get_with_employee(leave_id)
        if not leave_req:
            raise NotFoundError(f"LeaveRequest '{leave_id}' not found.")

        approver_emp, audit_actor = await self._validate_approver(approver_id, actor_user)

        if leave_req.status != "PENDING":
            raise BusinessRuleError(f"Cannot reject leave request in '{leave_req.status}' status.")

        old_status = leave_req.status
        leave_req.status = "REJECTED"
        leave_req.approved_by = approver_emp.id if approver_emp else None
        await self.leave_repo.save(leave_req)

        await self.leave_repo.add_transaction(
            LeaveTransaction(
                leave_request_id=leave_req.id,
                old_status=old_status,
                new_status="REJECTED",
                actor_id=approver_emp.id if approver_emp else None,
                note=note or "Rejected",
            )
        )
        await log_audit(
            self.db,
            actor_id=audit_actor,
            action="leave.reject",
            entity_type="leave_request",
            entity_id=str(leave_req.id),
            details={"note": note},
        )
        await self.db.commit()
        loaded = await self.leave_repo.get_with_employee(leave_req.id)
        return to_leave_out(loaded or leave_req)

    async def cancel_leave(
        self,
        leave_id: UUID,
        *,
        employee_identifier: Optional[str] = None,
        actor_user: Optional[User] = None,
        note: Optional[str] = None,
    ) -> LeaveOut:
        leave_req = await self.leave_repo.get_with_employee(leave_id)
        if not leave_req:
            raise NotFoundError(f"LeaveRequest '{leave_id}' not found.")

        # Owner-only enforcement
        if actor_user is not None:
            own_emp = await self.emp_repo.get_by_user_id(actor_user.id)
            if not own_emp or own_emp.id != leave_req.employee_id:
                raise UnauthorizedActionError("Only the requesting employee can cancel this leave.")
        elif employee_identifier:
            emp = await self._resolve_employee(employee_identifier)
            if emp.id != leave_req.employee_id:
                raise UnauthorizedActionError("Only the requesting employee can cancel this leave.")

        if leave_req.status != "PENDING":
            raise BusinessRuleError("Only PENDING leave requests can be cancelled.")

        old_status = leave_req.status
        leave_req.status = "CANCELLED"
        await self.leave_repo.save(leave_req)

        await self.leave_repo.add_transaction(
            LeaveTransaction(
                leave_request_id=leave_req.id,
                old_status=old_status,
                new_status="CANCELLED",
                actor_id=leave_req.employee_id,
                note=note or "Cancelled by employee",
            )
        )
        await log_audit(
            self.db,
            actor_id=actor_user.id if actor_user else None,
            action="leave.cancel",
            entity_type="leave_request",
            entity_id=str(leave_req.id),
        )
        await self.db.commit()
        loaded = await self.leave_repo.get_with_employee(leave_req.id)
        return to_leave_out(loaded or leave_req)

    async def reset_annual_balances(self, new_year: int, max_carryover: int = 5) -> int:
        """Yearly reset helper: resets used days and rolls over up to max_carryover EARNED days."""
        result = await self.db.scalars(select(LeaveBalance))
        balances = list(result.all())
        for bal in balances:
            carryover = min(max_carryover, bal.remaining("EARNED"))
            bal.casual_total = 12
            bal.casual_used = 0
            bal.sick_total = 8
            bal.sick_used = 0
            bal.earned_total = 15 + carryover
            bal.earned_used = 0
            bal.year = new_year
        await self.db.commit()
        return len(balances)
