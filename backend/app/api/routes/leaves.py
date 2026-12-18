"""Leave balance and leave request workflow routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.database import get_db
from app.models.leave import LeaveRequest
from app.models.user import User
from app.schemas.leave import (
    LeaveBalanceResponse,
    LeaveRequestCreate,
    LeaveRequestResponse,
    LeaveReviewRequest,
)
from app.security.audit import record_audit_log
from app.services.employee_service import EmployeeService
from app.services.leave_service import LeaveService
from app.utils.exceptions import AppException, ForbiddenError

router = APIRouter(prefix="/leaves", tags=["Leaves"])


def _to_leave_response(req: LeaveRequest) -> LeaveRequestResponse:
    resp = LeaveRequestResponse.model_validate(req)
    if req.employee:
        resp.employee_name = req.employee.full_name
    return resp


@router.get("/balances", response_model=list[LeaveBalanceResponse])
def get_leave_balances(
    employee_id: Optional[int] = Query(default=None),
    year: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LeaveBalanceResponse]:
    target_emp_id = employee_id
    if target_emp_id is None:
        emp = EmployeeService(db).get_employee_by_user_id(current_user.id)
        if not emp:
            return []
        target_emp_id = emp.id
    elif current_user.role == "employee":
        own = EmployeeService(db).get_employee_by_user_id(current_user.id)
        if not own or own.id != target_emp_id:
            raise ForbiddenError("Employees can only view their own leave balances.")

    balances = LeaveService(db).get_balances(target_emp_id, year=year)
    return [LeaveBalanceResponse.model_validate(b) for b in balances]


@router.get("", response_model=list[LeaveRequestResponse])
def list_leave_requests(
    employee_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LeaveRequestResponse]:
    target_emp_id = employee_id
    if current_user.role == "employee":
        own = EmployeeService(db).get_employee_by_user_id(current_user.id)
        if not own:
            return []
        target_emp_id = own.id

    requests = LeaveService(db).list_requests(
        employee_id=target_emp_id, status=status_filter
    )
    return [_to_leave_response(r) for r in requests]


@router.post("", response_model=LeaveRequestResponse, status_code=status.HTTP_201_CREATED)
def apply_leave(
    payload: LeaveRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeaveRequestResponse:
    target_emp_id = payload.employee_id
    if target_emp_id is None:
        own = EmployeeService(db).get_employee_by_user_id(current_user.id)
        if not own:
            raise AppException("Current user does not have a linked employee profile.")
        target_emp_id = own.id
    elif current_user.role == "employee":
        own = EmployeeService(db).get_employee_by_user_id(current_user.id)
        if not own or own.id != target_emp_id:
            raise ForbiddenError("Employees can only submit leave requests for themselves.")

    created = LeaveService(db).create_request(target_emp_id, payload)
    record_audit_log(
        db,
        user_id=current_user.id,
        action="leave.create",
        resource_type="leave_request",
        resource_id=str(created.id),
    )
    return _to_leave_response(created)


@router.patch("/{request_id}/review", response_model=LeaveRequestResponse)
def review_leave_request(
    request_id: int,
    payload: LeaveReviewRequest,
    reviewer: User = Depends(require_roles("admin", "hr_manager", "manager")),
    db: Session = Depends(get_db),
) -> LeaveRequestResponse:
    updated = LeaveService(db).review_request(request_id, reviewer.id, payload)
    record_audit_log(
        db,
        user_id=reviewer.id,
        action=f"leave.{payload.status}",
        resource_type="leave_request",
        resource_id=str(updated.id),
    )
    return _to_leave_response(updated)
