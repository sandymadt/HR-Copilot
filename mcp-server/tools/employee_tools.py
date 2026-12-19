"""MCP Tools 1-6: Employee directory, search, and lifecycle tools."""

import logging
from datetime import date
from typing import Annotated, Any, Callable, Optional
from uuid import UUID

from pydantic import Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.employee import (
    EmployeeCreate,
    EmployeeOut,
    EmployeeSearchResult,
    EmployeeUpdate,
)
from app.services.employee_service import EmployeeService, to_employee_out

logger = logging.getLogger(__name__)


async def get_employee_tool(db: AsyncSession, emp_id: str) -> EmployeeOut:
    """Fetch a single employee profile by employee code (e.g. EMP001)."""
    emp = await EmployeeService(db).get_employee(emp_id)
    return to_employee_out(emp)


async def search_employees_tool(
    db: AsyncSession,
    department: Optional[str] = None,
    designation: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
) -> EmployeeSearchResult:
    """Search employees filtered by department, designation, and/or status."""
    items = await EmployeeService(db).search_employees(
        department=department,
        designation=designation,
        status=status,
        limit=limit,
    )
    return EmployeeSearchResult(items=[to_employee_out(e) for e in items], total=len(items))


async def create_employee_tool(
    db: AsyncSession,
    emp_id: str,
    full_name: str,
    email: str,
    department_id: str,
    joining_date: str,
    designation: str = "Associate",
) -> EmployeeOut:
    """Create a new employee record and provision default leave balances (SENSITIVE)."""
    payload = EmployeeCreate(
        emp_id=emp_id,
        full_name=full_name,
        email=email,
        department_id=UUID(department_id),
        joining_date=date.fromisoformat(joining_date),
        designation=designation,
    )
    emp = await EmployeeService(db).create_employee(payload)
    return to_employee_out(emp)


async def update_employee_tool(
    db: AsyncSession,
    emp_id: str,
    fields: dict[str, Any],
) -> EmployeeOut:
    """Update allowed fields on an employee profile (SENSITIVE)."""
    payload = EmployeeUpdate.model_validate(fields)
    emp = await EmployeeService(db).update_employee(emp_id, payload)
    return to_employee_out(emp)


async def get_department_employees_tool(
    db: AsyncSession,
    department: str,
) -> EmployeeSearchResult:
    """List all employees belonging to a named department."""
    items = await EmployeeService(db).search_employees(department=department, limit=200)
    return EmployeeSearchResult(items=[to_employee_out(e) for e in items], total=len(items))


async def get_employee_count_tool(
    db: AsyncSession,
    department: Optional[str] = None,
) -> int:
    """Return active/on-leave employee headcount overall or within a department."""
    return await EmployeeService(db).get_employee_count(department=department)


def register_employee_tools(mcp: Any, session_provider: Callable[[], Any]) -> None:
    """Register Employee MCP tools 1-6 onto FastMCP."""

    @mcp.tool()
    async def get_employee(
        emp_id: Annotated[str, Field(description="Employee ID code such as EMP001")],
    ) -> EmployeeOut:
        """Retrieve full profile details for a single employee by emp_id."""
        logger.info("MCP tool get_employee(%s)", emp_id)
        async with session_provider() as db:
            return await get_employee_tool(db, emp_id)

    @mcp.tool()
    async def search_employees(
        department: Annotated[Optional[str], Field(description="Department name filter")] = None,
        designation: Annotated[Optional[str], Field(description="Job designation substring")] = None,
        status: Annotated[Optional[str], Field(description="ACTIVE | ON_LEAVE | TERMINATED")] = None,
        limit: Annotated[int, Field(ge=1, le=200, description="Max results")] = 50,
    ) -> EmployeeSearchResult:
        """Search employees by department, designation, or employment status."""
        logger.info("MCP tool search_employees(dept=%s, status=%s)", department, status)
        async with session_provider() as db:
            return await search_employees_tool(
                db, department=department, designation=designation, status=status, limit=limit
            )

    @mcp.tool()
    async def create_employee(
        emp_id: Annotated[str, Field(description="Unique employee code (EMP001)")],
        full_name: Annotated[str, Field(description="Employee full name")],
        email: Annotated[str, Field(description="Work email address")],
        department_id: Annotated[str, Field(description="Department UUID")],
        joining_date: Annotated[str, Field(description="ISO date YYYY-MM-DD")],
        designation: Annotated[str, Field(description="Job title")] = "Associate",
    ) -> EmployeeOut:
        """Create a new employee record (SENSITIVE: requires human confirmation)."""
        logger.info("MCP tool create_employee(%s)", emp_id)
        async with session_provider() as db:
            return await create_employee_tool(
                db,
                emp_id=emp_id,
                full_name=full_name,
                email=email,
                department_id=department_id,
                joining_date=joining_date,
                designation=designation,
            )

    @mcp.tool()
    async def update_employee(
        emp_id: Annotated[str, Field(description="Employee ID code such as EMP001")],
        fields: Annotated[dict[str, Any], Field(description="Dictionary of fields to update")],
    ) -> EmployeeOut:
        """Update an existing employee profile (SENSITIVE: requires human confirmation)."""
        logger.info("MCP tool update_employee(%s)", emp_id)
        async with session_provider() as db:
            return await update_employee_tool(db, emp_id=emp_id, fields=fields)

    @mcp.tool()
    async def get_department_employees(
        department: Annotated[str, Field(description="Department name, e.g. Engineering")],
    ) -> EmployeeSearchResult:
        """List employees belonging to a specific department."""
        logger.info("MCP tool get_department_employees(%s)", department)
        async with session_provider() as db:
            return await get_department_employees_tool(db, department=department)

    @mcp.tool()
    async def get_employee_count(
        department: Annotated[Optional[str], Field(description="Optional department name")] = None,
    ) -> int:
        """Count non-terminated employees globally or within a department."""
        logger.info("MCP tool get_employee_count(%s)", department)
        async with session_provider() as db:
            return await get_employee_count_tool(db, department=department)
