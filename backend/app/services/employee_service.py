"""Async Employee business service shared by REST routes and MCP tools."""

import re
from datetime import date
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.department import Department
from app.models.employee import Employee
from app.models.leave import LeaveBalance
from app.repositories.employee_repo import DepartmentRepository, EmployeeRepository
from app.schemas.employee import DepartmentCreate, EmployeeCreate, EmployeeOut, EmployeeUpdate
from app.security.audit import log_audit
from app.utils.exceptions import BusinessRuleError, ConflictError, NotFoundError

EMP_ID_PATTERN = re.compile(r"^EMP\d{3,}$")


def to_employee_out(emp: Employee) -> EmployeeOut:
    """Serialize Employee ORM instance including resolved department_name."""
    return EmployeeOut(
        id=emp.id,
        emp_id=emp.emp_id,
        user_id=emp.user_id,
        full_name=emp.full_name,
        email=emp.email,
        department_id=emp.department_id,
        department_name=emp.department.name if emp.department else None,
        designation=emp.designation,
        joining_date=emp.joining_date,
        manager_id=emp.manager_id,
        status=emp.status,
        created_at=emp.created_at,
        updated_at=emp.updated_at,
    )


class EmployeeService:
    """Encapsulates all employee and department business rules."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.emp_repo = EmployeeRepository(db)
        self.dept_repo = DepartmentRepository(db)

    async def list_departments(self) -> list[Department]:
        return await self.dept_repo.list_all(limit=200)

    async def create_department(
        self, payload: DepartmentCreate, actor_id: Optional[UUID] = None
    ) -> Department:
        if await self.dept_repo.get_by_name(payload.name):
            raise ConflictError(f"Department '{payload.name}' already exists.")
        dept = Department(name=payload.name.strip(), description=payload.description)
        saved = await self.dept_repo.save(dept)
        await log_audit(
            self.db,
            actor_id=actor_id,
            action="department.create",
            entity_type="department",
            entity_id=str(saved.id),
            details={"name": saved.name},
        )
        await self.db.commit()
        return saved

    async def search_employees(
        self,
        *,
        department: Optional[str] = None,
        designation: Optional[str] = None,
        status: Optional[str] = None,
        query: Optional[str] = None,
        limit: int = 50,
    ) -> list[Employee]:
        return await self.emp_repo.search(
            department=department,
            designation=designation,
            status=status,
            query=query,
            limit=limit,
        )

    async def get_employee(self, emp_id: str) -> Employee:
        emp = await self.emp_repo.get_by_emp_id(emp_id)
        if not emp:
            raise NotFoundError(f"Employee '{emp_id}' not found.")
        return emp

    async def get_employee_by_uuid(self, employee_uuid: UUID) -> Employee:
        emp = await self.emp_repo.get_by_id(employee_uuid)
        if not emp:
            raise NotFoundError(f"Employee '{employee_uuid}' not found.")
        return emp

    async def get_employee_by_user_id(self, user_id: UUID) -> Optional[Employee]:
        return await self.emp_repo.get_by_user_id(user_id)

    async def get_employee_count(self, department: Optional[str] = None) -> int:
        return await self.emp_repo.count(department=department)

    async def create_employee(
        self, payload: EmployeeCreate, actor_id: Optional[UUID] = None
    ) -> Employee:
        normalized_emp_id = payload.emp_id.strip().upper()
        if not EMP_ID_PATTERN.match(normalized_emp_id):
            raise BusinessRuleError("emp_id must match format EMP followed by at least 3 digits (e.g. EMP001).")

        if await self.emp_repo.get_by_emp_id(normalized_emp_id):
            raise ConflictError(f"Employee '{normalized_emp_id}' already exists.")
        if await self.emp_repo.get_by_email(payload.email):
            raise ConflictError(f"Employee email '{payload.email}' already exists.")

        dept = await self.dept_repo.get_by_id(payload.department_id)
        if not dept:
            raise BusinessRuleError(f"Department '{payload.department_id}' does not exist.")

        if payload.manager_id is not None:
            manager = await self.emp_repo.get_by_id(payload.manager_id)
            if not manager:
                raise BusinessRuleError(f"Manager '{payload.manager_id}' does not exist.")

        emp = Employee(
            emp_id=normalized_emp_id,
            user_id=payload.user_id,
            full_name=payload.full_name.strip(),
            email=payload.email.lower(),
            department_id=payload.department_id,
            designation=payload.designation.strip(),
            joining_date=payload.joining_date,
            manager_id=payload.manager_id,
            status="ACTIVE",
        )
        saved = await self.emp_repo.save(emp)

        # Auto-provision annual leave balance row for new hires
        self.db.add(
            LeaveBalance(
                employee_id=saved.id,
                casual_total=12,
                casual_used=0,
                sick_total=8,
                sick_used=0,
                earned_total=15,
                earned_used=0,
                year=date.today().year,
            )
        )
        await log_audit(
            self.db,
            actor_id=actor_id,
            action="employee.create",
            entity_type="employee",
            entity_id=saved.emp_id,
            details={"email": saved.email, "department": dept.name},
        )
        await self.db.commit()
        return await self.get_employee(saved.emp_id)

    async def update_employee(
        self, emp_id: str, payload: EmployeeUpdate, actor_id: Optional[UUID] = None
    ) -> Employee:
        emp = await self.get_employee(emp_id)
        updates = payload.model_dump(exclude_unset=True)

        if "email" in updates and updates["email"].lower() != emp.email:
            if await self.emp_repo.get_by_email(updates["email"]):
                raise ConflictError(f"Email '{updates['email']}' is already in use.")
            updates["email"] = updates["email"].lower()

        if "department_id" in updates and updates["department_id"] is not None:
            if not await self.dept_repo.get_by_id(updates["department_id"]):
                raise BusinessRuleError(f"Department '{updates['department_id']}' does not exist.")

        if "manager_id" in updates and updates["manager_id"] is not None:
            if updates["manager_id"] == emp.id:
                raise BusinessRuleError("An employee cannot be their own manager.")
            if not await self.emp_repo.get_by_id(updates["manager_id"]):
                raise BusinessRuleError(f"Manager '{updates['manager_id']}' does not exist.")

        for field, value in updates.items():
            setattr(emp, field, value)

        await self.emp_repo.save(emp)
        await log_audit(
            self.db,
            actor_id=actor_id,
            action="employee.update",
            entity_type="employee",
            entity_id=emp.emp_id,
            details={"updated_fields": sorted(updates.keys())},
        )
        await self.db.commit()
        return await self.get_employee(emp.emp_id)

    async def deactivate_employee(
        self,
        emp_id: str,
        actor_id: Optional[UUID] = None,
        hard_delete: bool = False,
    ) -> EmployeeOut:
        emp = await self.get_employee(emp_id)
        out = to_employee_out(emp)
        if hard_delete:
            await self.emp_repo.delete(emp)
            await log_audit(
                self.db,
                actor_id=actor_id,
                action="employee.hard_delete",
                entity_type="employee",
                entity_id=emp_id,
            )
            await self.db.commit()
            return out

        emp.status = "TERMINATED"
        await self.emp_repo.save(emp)
        await log_audit(
            self.db,
            actor_id=actor_id,
            action="employee.deactivate",
            entity_type="employee",
            entity_id=emp.emp_id,
        )
        await self.db.commit()
        return to_employee_out(await self.get_employee(emp.emp_id))
