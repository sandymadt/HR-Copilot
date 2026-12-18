"""Employee directory, department, and onboarding routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.database import get_db
from app.models.user import User
from app.schemas.employee import (
    DepartmentCreate,
    DepartmentResponse,
    EmployeeCreate,
    EmployeeListResponse,
    EmployeeResponse,
    EmployeeUpdate,
    OnboardingTaskCreate,
    OnboardingTaskResponse,
    OnboardingTaskUpdate,
)
from app.security.audit import record_audit_log
from app.services.employee_service import EmployeeService
from app.services.onboarding_service import OnboardingService

router = APIRouter(prefix="/employees", tags=["Employees"])
onboarding_router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


@router.get("/departments", response_model=list[DepartmentResponse])
def list_departments(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DepartmentResponse]:
    depts = EmployeeService(db).list_departments()
    return [DepartmentResponse.model_validate(d) for d in depts]


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    current_user: User = Depends(require_roles("admin", "hr_manager")),
    db: Session = Depends(get_db),
) -> DepartmentResponse:
    dept = EmployeeService(db).create_department(payload)
    record_audit_log(
        db,
        user_id=current_user.id,
        action="department.create",
        resource_type="department",
        resource_id=str(dept.id),
    )
    return DepartmentResponse.model_validate(dept)


@router.get("", response_model=EmployeeListResponse)
def list_employees(
    q: Optional[str] = Query(default=None, description="Search by name, email, title, or code"),
    department_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmployeeListResponse:
    items, total = EmployeeService(db).search_employees(
        query=q,
        department_id=department_id,
        status=status_filter,
        skip=skip,
        limit=limit,
    )
    return EmployeeListResponse(
        items=[EmployeeResponse.model_validate(e) for e in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: int,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmployeeResponse:
    emp = EmployeeService(db).get_employee(employee_id)
    return EmployeeResponse.model_validate(emp)


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    current_user: User = Depends(require_roles("admin", "hr_manager")),
    db: Session = Depends(get_db),
) -> EmployeeResponse:
    emp = EmployeeService(db).create_employee(payload)
    OnboardingService(db).provision_default_checklist(emp.id)
    record_audit_log(
        db,
        user_id=current_user.id,
        action="employee.create",
        resource_type="employee",
        resource_id=str(emp.id),
    )
    return EmployeeResponse.model_validate(emp)


@router.patch("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    current_user: User = Depends(require_roles("admin", "hr_manager")),
    db: Session = Depends(get_db),
) -> EmployeeResponse:
    emp = EmployeeService(db).update_employee(employee_id, payload)
    record_audit_log(
        db,
        user_id=current_user.id,
        action="employee.update",
        resource_type="employee",
        resource_id=str(emp.id),
    )
    return EmployeeResponse.model_validate(emp)


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(
    employee_id: int,
    current_user: User = Depends(require_roles("admin", "hr_manager")),
    db: Session = Depends(get_db),
) -> None:
    EmployeeService(db).delete_employee(employee_id)
    record_audit_log(
        db,
        user_id=current_user.id,
        action="employee.delete",
        resource_type="employee",
        resource_id=str(employee_id),
    )


@onboarding_router.get("/tasks", response_model=list[OnboardingTaskResponse])
def list_onboarding_tasks(
    employee_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OnboardingTaskResponse]:
    target_emp_id = employee_id
    if current_user.role == "employee" and target_emp_id is None:
        emp = EmployeeService(db).get_employee_by_user_id(current_user.id)
        target_emp_id = emp.id if emp else -1
    tasks = OnboardingService(db).list_tasks(employee_id=target_emp_id)
    return [OnboardingTaskResponse.model_validate(t) for t in tasks]


@onboarding_router.post(
    "/tasks", response_model=OnboardingTaskResponse, status_code=status.HTTP_201_CREATED
)
def create_onboarding_task(
    payload: OnboardingTaskCreate,
    _current_user: User = Depends(require_roles("admin", "hr_manager", "manager")),
    db: Session = Depends(get_db),
) -> OnboardingTaskResponse:
    task = OnboardingService(db).create_task(payload)
    return OnboardingTaskResponse.model_validate(task)


@onboarding_router.patch("/tasks/{task_id}", response_model=OnboardingTaskResponse)
def update_onboarding_task(
    task_id: int,
    payload: OnboardingTaskUpdate,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OnboardingTaskResponse:
    task = OnboardingService(db).update_task(task_id, payload)
    return OnboardingTaskResponse.model_validate(task)
