"""Employee and Department business logic."""

from datetime import date
from typing import Optional

from sqlalchemy.orm import Session

from app.models.department import Department
from app.models.employee import Employee
from app.models.leave import LeaveBalance
from app.repositories.employee_repo import DepartmentRepository, EmployeeRepository
from app.schemas.employee import DepartmentCreate, EmployeeCreate, EmployeeUpdate
from app.utils.exceptions import ConflictError, NotFoundError

DEFAULT_LEAVE_ENTITLEMENTS = {
    "annual": 20.0,
    "sick": 10.0,
    "parental": 30.0,
    "unpaid": 30.0,
}


class EmployeeService:
    """Service layer for employee directory and department operations."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.emp_repo = EmployeeRepository(db)
        self.dept_repo = DepartmentRepository(db)

    def list_departments(self) -> list[Department]:
        return self.dept_repo.list_all(limit=200)

    def create_department(self, payload: DepartmentCreate) -> Department:
        if self.dept_repo.get_by_code(payload.code) or self.dept_repo.get_by_name(payload.name):
            raise ConflictError("Department with the same code or name already exists.")
        dept = Department(**payload.model_dump())
        return self.dept_repo.create(dept)

    def search_employees(
        self,
        query: Optional[str] = None,
        department_id: Optional[int] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[Employee], int]:
        return self.emp_repo.search(
            query=query,
            department_id=department_id,
            status=status,
            skip=skip,
            limit=limit,
        )

    def get_employee(self, employee_id: int) -> Employee:
        employee = self.emp_repo.get_with_relations(employee_id)
        if not employee:
            raise NotFoundError("Employee", employee_id)
        return employee

    def get_employee_by_user_id(self, user_id: int) -> Optional[Employee]:
        return self.emp_repo.get_by_user_id(user_id)

    def create_employee(self, payload: EmployeeCreate) -> Employee:
        if self.emp_repo.get_by_email(payload.email):
            raise ConflictError(f"Employee with email '{payload.email}' already exists.")
        if self.emp_repo.get_by_code(payload.employee_code):
            raise ConflictError(f"Employee code '{payload.employee_code}' already exists.")
        if payload.department_id is not None and not self.dept_repo.get_by_id(payload.department_id):
            raise NotFoundError("Department", payload.department_id)

        employee = Employee(**payload.model_dump())
        created = self.emp_repo.create(employee)

        # Initialize default annual leave balances for the current year
        current_year = date.today().year
        for leave_type, days in DEFAULT_LEAVE_ENTITLEMENTS.items():
            self.db.add(
                LeaveBalance(
                    employee_id=created.id,
                    leave_type=leave_type,
                    year=current_year,
                    total_days=days,
                    used_days=0.0,
                )
            )
        self.db.commit()
        return self.get_employee(created.id)

    def update_employee(self, employee_id: int, payload: EmployeeUpdate) -> Employee:
        employee = self.get_employee(employee_id)
        updates = payload.model_dump(exclude_unset=True)

        if "email" in updates and updates["email"] != employee.email:
            existing = self.emp_repo.get_by_email(updates["email"])
            if existing and existing.id != employee_id:
                raise ConflictError(f"Email '{updates['email']}' is already in use.")

        if "department_id" in updates and updates["department_id"] is not None:
            if not self.dept_repo.get_by_id(updates["department_id"]):
                raise NotFoundError("Department", updates["department_id"])

        for field, value in updates.items():
            setattr(employee, field, value)

        self.emp_repo.update(employee)
        return self.get_employee(employee_id)

    def delete_employee(self, employee_id: int) -> None:
        employee = self.get_employee(employee_id)
        self.emp_repo.delete(employee)
