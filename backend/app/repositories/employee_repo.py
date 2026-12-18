"""Repositories for Employee and Department models."""

from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.department import Department
from app.models.employee import Employee
from app.repositories.base import BaseRepository


class DepartmentRepository(BaseRepository[Department]):
    """Data access for departments."""

    def __init__(self, db: Session) -> None:
        super().__init__(Department, db)

    def get_by_code(self, code: str) -> Optional[Department]:
        stmt = select(Department).where(Department.code == code)
        return self.db.scalar(stmt)

    def get_by_name(self, name: str) -> Optional[Department]:
        stmt = select(Department).where(func.lower(Department.name) == name.lower())
        return self.db.scalar(stmt)


class EmployeeRepository(BaseRepository[Employee]):
    """Data access for employees with filtering and search."""

    def __init__(self, db: Session) -> None:
        super().__init__(Employee, db)

    def get_with_relations(self, employee_id: int) -> Optional[Employee]:
        stmt = (
            select(Employee)
            .options(joinedload(Employee.department))
            .where(Employee.id == employee_id)
        )
        return self.db.scalar(stmt)

    def get_by_email(self, email: str) -> Optional[Employee]:
        stmt = select(Employee).where(func.lower(Employee.email) == email.lower())
        return self.db.scalar(stmt)

    def get_by_code(self, employee_code: str) -> Optional[Employee]:
        stmt = select(Employee).where(Employee.employee_code == employee_code)
        return self.db.scalar(stmt)

    def get_by_user_id(self, user_id: int) -> Optional[Employee]:
        stmt = select(Employee).where(Employee.user_id == user_id)
        return self.db.scalar(stmt)

    def search(
        self,
        query: Optional[str] = None,
        department_id: Optional[int] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[Employee], int]:
        stmt = select(Employee).options(joinedload(Employee.department))
        count_stmt = select(func.count(Employee.id))

        filters = []
        if query:
            pattern = f"%{query.strip()}%"
            filters.append(
                or_(
                    Employee.first_name.ilike(pattern),
                    Employee.last_name.ilike(pattern),
                    Employee.email.ilike(pattern),
                    Employee.title.ilike(pattern),
                    Employee.employee_code.ilike(pattern),
                )
            )
        if department_id is not None:
            filters.append(Employee.department_id == department_id)
        if status:
            filters.append(Employee.status == status)

        for cond in filters:
            stmt = stmt.where(cond)
            count_stmt = count_stmt.where(cond)

        total = int(self.db.scalar(count_stmt) or 0)
        items = list(
            self.db.scalars(
                stmt.order_by(Employee.id.asc()).offset(skip).limit(limit)
            ).all()
        )
        return items, total
