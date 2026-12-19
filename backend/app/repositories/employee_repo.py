"""Async repositories for Department and Employee."""

from typing import Optional
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.department import Department
from app.models.employee import Employee
from app.repositories.base import BaseRepository


class DepartmentRepository(BaseRepository[Department]):
    """Data access for departments."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Department, db)

    async def get_by_name(self, name: str) -> Optional[Department]:
        stmt = select(Department).where(func.lower(Department.name) == name.strip().lower())
        return await self.db.scalar(stmt)


class EmployeeRepository(BaseRepository[Employee]):
    """Data access for employees with rich filtering."""

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Employee, db)

    async def get_by_emp_id(self, emp_id: str) -> Optional[Employee]:
        stmt = (
            select(Employee)
            .options(selectinload(Employee.department))
            .where(func.upper(Employee.emp_id) == emp_id.strip().upper())
        )
        return await self.db.scalar(stmt)

    async def get_by_email(self, email: str) -> Optional[Employee]:
        stmt = select(Employee).where(func.lower(Employee.email) == email.strip().lower())
        return await self.db.scalar(stmt)

    async def get_by_user_id(self, user_id: UUID) -> Optional[Employee]:
        stmt = (
            select(Employee)
            .options(selectinload(Employee.department))
            .where(Employee.user_id == user_id)
        )
        return await self.db.scalar(stmt)

    async def search(
        self,
        *,
        department: Optional[str] = None,
        designation: Optional[str] = None,
        status: Optional[str] = None,
        query: Optional[str] = None,
        limit: int = 50,
    ) -> list[Employee]:
        stmt = select(Employee).options(selectinload(Employee.department))

        if department:
            dept_clean = department.strip()
            stmt = stmt.join(Employee.department).where(
                or_(
                    func.lower(Department.name) == dept_clean.lower(),
                    Department.name.ilike(f"%{dept_clean}%"),
                )
            )
        if designation:
            stmt = stmt.where(Employee.designation.ilike(f"%{designation.strip()}%"))
        if status:
            stmt = stmt.where(Employee.status == status.strip().upper())
        if query:
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Employee.emp_id.ilike(pattern),
                    Employee.full_name.ilike(pattern),
                    Employee.email.ilike(pattern),
                    Employee.designation.ilike(pattern),
                )
            )

        stmt = stmt.order_by(Employee.emp_id.asc()).limit(limit)
        result = await self.db.scalars(stmt)
        return list(result.all())

    async def count(self, department: Optional[str] = None) -> int:
        stmt = select(func.count(Employee.id)).where(Employee.status != "TERMINATED")
        if department:
            stmt = stmt.join(Employee.department).where(
                func.lower(Department.name) == department.strip().lower()
            )
        val = await self.db.scalar(stmt)
        return int(val or 0)
