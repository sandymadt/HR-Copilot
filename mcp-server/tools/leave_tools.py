"""MCP Tools 7-12: Leave balances, applications, history, and approvals."""

import logging
from datetime import date
from typing import Annotated, Any, Callable, Optional
from uuid import UUID

from pydantic import Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.leave import LeaveApplyRequest, LeaveBalanceOut, LeaveOut
from app.services.leave_service import LeaveService

logger = logging.getLogger(__name__)


async def apply_leave_tool(
    db: AsyncSession,
    employee_id: str,
    leave_type: str,
    start_date: str,
    end_date: str,
    reason: Optional[str] = None,
) -> LeaveOut:
    """Apply for CASUAL, SICK, or EARNED leave for an employee."""
    payload = LeaveApplyRequest(
        employee_id=employee_id,
        leave_type=leave_type.upper(),  # type: ignore[arg-type]
        start_date=date.fromisoformat(start_date),
        end_date=date.fromisoformat(end_date),
        reason=reason,
    )
    return await LeaveService(db).apply_leave(payload)


async def get_leave_balance_tool(db: AsyncSession, employee_id: str) -> LeaveBalanceOut:
    """Get remaining CASUAL, SICK, and EARNED leave days for an employee."""
    return await LeaveService(db).get_leave_balance(employee_id)


async def get_leave_history_tool(
    db: AsyncSession, employee_id: str, limit: int = 20
) -> list[LeaveOut]:
    """List past and pending leave requests for an employee."""
    return await LeaveService(db).get_leave_history(employee_id, limit=limit)


async def approve_leave_tool(
    db: AsyncSession, leave_id: str, approver_id: str
) -> LeaveOut:
    """Approve a pending leave request (SENSITIVE)."""
    return await LeaveService(db).approve_leave(UUID(leave_id), approver_id=approver_id)


async def reject_leave_tool(
    db: AsyncSession, leave_id: str, approver_id: str, note: Optional[str] = None
) -> LeaveOut:
    """Reject a pending leave request (SENSITIVE)."""
    return await LeaveService(db).reject_leave(
        UUID(leave_id), approver_id=approver_id, note=note
    )


async def get_pending_leaves_tool(db: AsyncSession) -> list[LeaveOut]:
    """Return all pending leave requests awaiting HR approval."""
    return await LeaveService(db).get_pending_leaves()


def register_leave_tools(mcp: Any, session_provider: Callable[[], Any]) -> None:
    """Register Leave MCP tools 7-12 onto FastMCP."""

    @mcp.tool()
    async def apply_leave(
        employee_id: Annotated[str, Field(description="Employee ID code such as EMP001")],
        leave_type: Annotated[str, Field(description="CASUAL | SICK | EARNED")],
        start_date: Annotated[str, Field(description="Start date YYYY-MM-DD")],
        end_date: Annotated[str, Field(description="End date YYYY-MM-DD")],
        reason: Annotated[Optional[str], Field(description="Optional reason")] = None,
    ) -> LeaveOut:
        """Submit a new leave request for an employee."""
        logger.info("MCP tool apply_leave(%s, %s)", employee_id, leave_type)
        async with session_provider() as db:
            return await apply_leave_tool(
                db,
                employee_id=employee_id,
                leave_type=leave_type,
                start_date=start_date,
                end_date=end_date,
                reason=reason,
            )

    @mcp.tool()
    async def get_leave_balance(
        employee_id: Annotated[str, Field(description="Employee ID code such as EMP001")],
    ) -> LeaveBalanceOut:
        """Retrieve remaining leave balances for an employee."""
        logger.info("MCP tool get_leave_balance(%s)", employee_id)
        async with session_provider() as db:
            return await get_leave_balance_tool(db, employee_id=employee_id)

    @mcp.tool()
    async def get_leave_history(
        employee_id: Annotated[str, Field(description="Employee ID code such as EMP001")],
        limit: Annotated[int, Field(ge=1, le=100, description="Max requests")] = 20,
    ) -> list[LeaveOut]:
        """Fetch leave request history for an employee."""
        logger.info("MCP tool get_leave_history(%s)", employee_id)
        async with session_provider() as db:
            return await get_leave_history_tool(db, employee_id=employee_id, limit=limit)

    @mcp.tool()
    async def approve_leave(
        leave_id: Annotated[str, Field(description="UUID of the leave request")],
        approver_id: Annotated[str, Field(description="Approver emp_id (HR_MANAGER or ADMIN)")],
    ) -> LeaveOut:
        """Approve a pending leave request (SENSITIVE: requires human confirmation)."""
        logger.info("MCP tool approve_leave(%s)", leave_id)
        async with session_provider() as db:
            return await approve_leave_tool(db, leave_id=leave_id, approver_id=approver_id)

    @mcp.tool()
    async def reject_leave(
        leave_id: Annotated[str, Field(description="UUID of the leave request")],
        approver_id: Annotated[str, Field(description="Approver emp_id (HR_MANAGER or ADMIN)")],
        note: Annotated[Optional[str], Field(description="Optional rejection reason")] = None,
    ) -> LeaveOut:
        """Reject a pending leave request (SENSITIVE: requires human confirmation)."""
        logger.info("MCP tool reject_leave(%s)", leave_id)
        async with session_provider() as db:
            return await reject_leave_tool(
                db, leave_id=leave_id, approver_id=approver_id, note=note
            )

    @mcp.tool()
    async def get_pending_leaves() -> list[LeaveOut]:
        """List all pending leave requests awaiting approval."""
        logger.info("MCP tool get_pending_leaves()")
        async with session_provider() as db:
            return await get_pending_leaves_tool(db)
