"""Employee and Department REST routes with hierarchical RBAC."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RoleGuard, get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.employee import (
    DepartmentCreate,
    DepartmentOut,
    EmployeeCountOut,
    EmployeeCreate,
    EmployeeOut,
    EmployeeSearchResult,
    EmployeeUpdate,
)
from app.security.rbac import has_min_role
from app.services.employee_service import EmployeeService, to_employee_out
from app.utils.exceptions import UnauthorizedActionError

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.get("/departments", response_model=list[DepartmentOut])
async def list_departments(
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DepartmentOut]:
    depts = await EmployeeService(db).list_departments()
    return [DepartmentOut.model_validate(d) for d in depts]


@router.post("/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
async def create_department(
    payload: DepartmentCreate,
    current_user: User = Depends(RoleGuard("HR_MANAGER")),
    db: AsyncSession = Depends(get_db),
) -> DepartmentOut:
    dept = await EmployeeService(db).create_department(payload, actor_id=current_user.id)
    return DepartmentOut.model_validate(dept)


@router.get("/count", response_model=EmployeeCountOut)
async def count_employees(
    department: Optional[str] = Query(default=None),
    _user: User = Depends(RoleGuard("HR_EXECUTIVE")),
    db: AsyncSession = Depends(get_db),
) -> EmployeeCountOut:
    count = await EmployeeService(db).get_employee_count(department=department)
    return EmployeeCountOut(count=count, department=department)


@router.get("", response_model=EmployeeSearchResult)
async def list_employees(
    department: Optional[str] = Query(default=None),
    designation: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    _user: User = Depends(RoleGuard("HR_EXECUTIVE")),
    db: AsyncSession = Depends(get_db),
) -> EmployeeSearchResult:
    items = await EmployeeService(db).search_employees(
        department=department,
        designation=designation,
        status=status_filter,
        query=q,
        limit=limit,
    )
    return EmployeeSearchResult(
        items=[to_employee_out(e) for e in items],
        total=len(items),
    )


@router.post("", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
async def create_employee(
    payload: EmployeeCreate,
    current_user: User = Depends(RoleGuard("HR_MANAGER")),
    db: AsyncSession = Depends(get_db),
) -> EmployeeOut:
    emp = await EmployeeService(db).create_employee(payload, actor_id=current_user.id)
    return to_employee_out(emp)


@router.get("/{emp_id}", response_model=EmployeeOut)
async def get_employee(
    emp_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EmployeeOut:
    service = EmployeeService(db)
    if not has_min_role(current_user, "HR_EXECUTIVE"):
        own = await service.get_employee_by_user_id(current_user.id)
        if not own or own.emp_id.upper() != emp_id.strip().upper():
            raise UnauthorizedActionError("Employees may only read their own employee record.")
    emp = await service.get_employee(emp_id)
    return to_employee_out(emp)


@router.put("/{emp_id}", response_model=EmployeeOut)
async def update_employee(
    emp_id: str,
    payload: EmployeeUpdate,
    current_user: User = Depends(RoleGuard("HR_MANAGER")),
    db: AsyncSession = Depends(get_db),
) -> EmployeeOut:
    emp = await EmployeeService(db).update_employee(emp_id, payload, actor_id=current_user.id)
    return to_employee_out(emp)


@router.delete("/{emp_id}", response_model=EmployeeOut)
async def delete_employee(
    emp_id: str,
    hard: bool = Query(default=False),
    current_user: User = Depends(RoleGuard("HR_MANAGER")),
    db: AsyncSession = Depends(get_db),
) -> EmployeeOut:
    if hard and not has_min_role(current_user, "ADMIN"):
        raise UnauthorizedActionError("Hard deletion requires ADMIN role.")
    return await EmployeeService(db).deactivate_employee(
        emp_id, actor_id=current_user.id, hard_delete=hard
    )
