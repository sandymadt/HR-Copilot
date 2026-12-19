"""Leave Management REST routes with hierarchical RBAC."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RoleGuard, get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.leave import (
    LeaveApplyRequest,
    LeaveApproveRequest,
    LeaveBalanceOut,
    LeaveCancelRequest,
    LeaveOut,
    LeaveRejectRequest,
)
from app.security.rbac import has_min_role
from app.services.employee_service import EmployeeService
from app.services.leave_service import LeaveService
from app.utils.exceptions import UnauthorizedActionError

router = APIRouter(prefix="/leaves", tags=["Leaves"])


@router.post("", response_model=LeaveOut, status_code=status.HTTP_201_CREATED)
async def apply_leave(
    payload: LeaveApplyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeaveOut:
    if not has_min_role(current_user, "HR_EXECUTIVE"):
        own = await EmployeeService(db).get_employee_by_user_id(current_user.id)
        if not own or own.emp_id.upper() != payload.employee_id.strip().upper():
            raise UnauthorizedActionError("Employees can only apply for leave on their own behalf.")
    return await LeaveService(db).apply_leave(payload, actor_user_id=current_user.id)


@router.get("", response_model=list[LeaveOut])
async def list_leaves(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    employee_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[LeaveOut]:
    target_emp_id = employee_id
    if not has_min_role(current_user, "HR_EXECUTIVE"):
        own = await EmployeeService(db).get_employee_by_user_id(current_user.id)
        if not own:
            return []
        if target_emp_id and target_emp_id.strip().upper() != own.emp_id.upper():
            raise UnauthorizedActionError("Employees can only view their own leave requests.")
        target_emp_id = own.emp_id
    return await LeaveService(db).list_leaves(
        status=status_filter, employee_id=target_emp_id, limit=limit
    )


@router.get("/balance/{employee_id}", response_model=LeaveBalanceOut)
async def get_leave_balance(
    employee_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeaveBalanceOut:
    if not has_min_role(current_user, "HR_EXECUTIVE"):
        own = await EmployeeService(db).get_employee_by_user_id(current_user.id)
        if not own or own.emp_id.upper() != employee_id.strip().upper():
            raise UnauthorizedActionError("Employees can only read their own leave balance.")
    return await LeaveService(db).get_leave_balance(employee_id)


@router.post("/{leave_id}/approve", response_model=LeaveOut)
async def approve_leave(
    leave_id: UUID,
    payload: Optional[LeaveApproveRequest] = Body(default=None),
    current_user: User = Depends(RoleGuard("HR_MANAGER")),
    db: AsyncSession = Depends(get_db),
) -> LeaveOut:
    body = payload or LeaveApproveRequest()
    return await LeaveService(db).approve_leave(
        leave_id,
        approver_id=body.approver_id,
        actor_user=current_user,
        note=body.note,
    )


@router.post("/{leave_id}/reject", response_model=LeaveOut)
async def reject_leave(
    leave_id: UUID,
    payload: Optional[LeaveRejectRequest] = Body(default=None),
    current_user: User = Depends(RoleGuard("HR_MANAGER")),
    db: AsyncSession = Depends(get_db),
) -> LeaveOut:
    body = payload or LeaveRejectRequest()
    return await LeaveService(db).reject_leave(
        leave_id,
        approver_id=body.approver_id,
        actor_user=current_user,
        note=body.note,
    )


@router.post("/{leave_id}/cancel", response_model=LeaveOut)
async def cancel_leave(
    leave_id: UUID,
    payload: Optional[LeaveCancelRequest] = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeaveOut:
    body = payload or LeaveCancelRequest()
    return await LeaveService(db).cancel_leave(
        leave_id,
        employee_identifier=body.employee_id,
        actor_user=current_user,
        note=body.note,
    )
