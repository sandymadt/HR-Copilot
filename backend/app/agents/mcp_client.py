"""In-process MCP client exposing all 15 HR Copilot tools directly to HRAgent.

Mentor note:
Running tools in-process via `InProcessMCPClient` inside the FastAPI worker
avoids subprocess spawn overhead on every chat request while keeping the exact
same tool schemas, validation, and service-layer calls as the standalone stdio
`mcp-server`.
"""

from datetime import date
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.employee import EmployeeCreate, EmployeeSearchResult, EmployeeUpdate
from app.schemas.leave import LeaveApplyRequest
from app.services.analytics_service import AnalyticsService
from app.services.employee_service import EmployeeService, to_employee_out
from app.services.leave_service import LeaveService
from app.services.onboarding_service import OnboardingService
from app.services.policy_service import PolicyService
from app.utils.exceptions import AppException, BusinessRuleError

SENSITIVE_TOOLS = {
    "create_employee",
    "update_employee",
    "approve_leave",
    "reject_leave",
}

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "get_employee",
        "description": "Retrieve full profile details for a single employee by emp_id (e.g. EMP001).",
        "parameters": {
            "type": "object",
            "properties": {
                "emp_id": {"type": "string", "description": "Employee code like EMP001"},
            },
            "required": ["emp_id"],
        },
    },
    {
        "name": "search_employees",
        "description": "Search employees by department, designation, or employment status.",
        "parameters": {
            "type": "object",
            "properties": {
                "department": {"type": "string", "description": "Department name filter"},
                "designation": {"type": "string", "description": "Designation substring"},
                "status": {
                    "type": "string",
                    "enum": ["ACTIVE", "ON_LEAVE", "TERMINATED"],
                    "description": "Employment status",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
            },
            "required": [],
        },
    },
    {
        "name": "create_employee",
        "description": "Create a new employee record (SENSITIVE: requires human confirmation).",
        "parameters": {
            "type": "object",
            "properties": {
                "emp_id": {"type": "string", "description": "Unique employee ID (e.g. EMP042)"},
                "full_name": {"type": "string"},
                "email": {"type": "string"},
                "department_id": {"type": "string", "description": "Department UUID"},
                "joining_date": {"type": "string", "description": "YYYY-MM-DD"},
                "designation": {"type": "string", "default": "Associate"},
            },
            "required": ["emp_id", "full_name", "email", "department_id", "joining_date"],
        },
    },
    {
        "name": "update_employee",
        "description": "Update an existing employee profile (SENSITIVE: requires human confirmation).",
        "parameters": {
            "type": "object",
            "properties": {
                "emp_id": {"type": "string"},
                "fields": {"type": "object", "description": "Key-value map of fields to update"},
            },
            "required": ["emp_id", "fields"],
        },
    },
    {
        "name": "get_department_employees",
        "description": "List all employees in a specific department.",
        "parameters": {
            "type": "object",
            "properties": {
                "department": {"type": "string", "description": "Department name"},
            },
            "required": ["department"],
        },
    },
    {
        "name": "get_employee_count",
        "description": "Count active/on-leave employees globally or within a department.",
        "parameters": {
            "type": "object",
            "properties": {
                "department": {"type": "string", "description": "Optional department name"},
            },
            "required": [],
        },
    },
    {
        "name": "apply_leave",
        "description": "Submit a leave request (CASUAL, SICK, or EARNED) for an employee.",
        "parameters": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string", "description": "Employee code like EMP001"},
                "leave_type": {"type": "string", "enum": ["CASUAL", "SICK", "EARNED"]},
                "start_date": {"type": "string", "description": "YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "YYYY-MM-DD"},
                "reason": {"type": "string"},
            },
            "required": ["employee_id", "leave_type", "start_date", "end_date"],
        },
    },
    {
        "name": "get_leave_balance",
        "description": "Get CASUAL, SICK, and EARNED leave balances for an employee.",
        "parameters": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string", "description": "Employee code like EMP001"},
            },
            "required": ["employee_id"],
        },
    },
    {
        "name": "get_leave_history",
        "description": "Get historical and pending leave requests for an employee.",
        "parameters": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
            },
            "required": ["employee_id"],
        },
    },
    {
        "name": "approve_leave",
        "description": "Approve a pending leave request (SENSITIVE: requires human confirmation).",
        "parameters": {
            "type": "object",
            "properties": {
                "leave_id": {"type": "string", "description": "LeaveRequest UUID"},
                "approver_id": {"type": "string", "description": "Approver emp_id"},
            },
            "required": ["leave_id", "approver_id"],
        },
    },
    {
        "name": "reject_leave",
        "description": "Reject a pending leave request (SENSITIVE: requires human confirmation).",
        "parameters": {
            "type": "object",
            "properties": {
                "leave_id": {"type": "string", "description": "LeaveRequest UUID"},
                "approver_id": {"type": "string", "description": "Approver emp_id"},
                "note": {"type": "string"},
            },
            "required": ["leave_id", "approver_id"],
        },
    },
    {
        "name": "get_pending_leaves",
        "description": "List all pending leave requests awaiting HR approval.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "search_hr_policies",
        "description": "Search uploaded HR policy documents using RAG.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "top_k": {"type": "integer", "minimum": 1, "maximum": 10, "default": 3},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_onboarding_checklist",
        "description": "Get onboarding checklist tasks and completion percentage for an employee.",
        "parameters": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string", "description": "Employee code like EMP024"},
            },
            "required": ["employee_id"],
        },
    },
    {
        "name": "generate_hr_report",
        "description": "Generate a monthly HR summary report for a YYYY-MM period.",
        "parameters": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "description": "Month in YYYY-MM format"},
            },
            "required": ["period"],
        },
    },
]


def _serialize(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, list):
        return [_serialize(v) for v in value]
    return value


class InProcessMCPClient:
    """Dispatches MCP tool calls in-process against the shared async service layer."""

    def __init__(self, db: Optional[AsyncSession] = None) -> None:
        self.db = db

    def get_tool_definitions(self) -> list[dict[str, Any]]:
        """Return JSON-schema definitions for all 15 MCP tools."""
        return TOOL_DEFINITIONS

    def is_sensitive(self, tool_name: str) -> bool:
        return tool_name in SENSITIVE_TOOLS

    async def call_tool(
        self,
        tool_name: str,
        arguments: Optional[dict[str, Any]] = None,
        *,
        actor_user: Optional[User] = None,
    ) -> dict[str, Any]:
        if self.db is None:
            raise RuntimeError("InProcessMCPClient requires an AsyncSession to execute tools.")
        args = arguments or {}
        try:
            raw = await self._dispatch(tool_name, args, actor_user=actor_user)
            return {
                "tool_name": tool_name,
                "arguments": args,
                "success": True,
                "result": _serialize(raw),
            }
        except AppException as exc:
            return {
                "tool_name": tool_name,
                "arguments": args,
                "success": False,
                "result": {"error": exc.message, "status_code": exc.status_code},
            }
        except Exception as exc:
            return {
                "tool_name": tool_name,
                "arguments": args,
                "success": False,
                "result": {"error": str(exc)},
            }

    async def _dispatch(
        self,
        tool_name: str,
        args: dict[str, Any],
        *,
        actor_user: Optional[User] = None,
    ) -> Any:
        assert self.db is not None
        actor_id = actor_user.id if actor_user else None

        if tool_name == "get_employee":
            emp = await EmployeeService(self.db).get_employee(str(args["emp_id"]))
            return to_employee_out(emp)

        if tool_name == "search_employees":
            items = await EmployeeService(self.db).search_employees(
                department=args.get("department"),
                designation=args.get("designation"),
                status=args.get("status"),
                limit=int(args.get("limit", 50)),
            )
            return EmployeeSearchResult(
                items=[to_employee_out(e) for e in items],
                total=len(items),
            )

        if tool_name == "create_employee":
            payload = EmployeeCreate(
                emp_id=str(args["emp_id"]),
                full_name=str(args["full_name"]),
                email=str(args["email"]),
                department_id=UUID(str(args["department_id"])),
                joining_date=date.fromisoformat(str(args["joining_date"])),
                designation=str(args.get("designation", "Associate")),
            )
            emp = await EmployeeService(self.db).create_employee(payload, actor_id=actor_id)
            return to_employee_out(emp)

        if tool_name == "update_employee":
            payload_upd = EmployeeUpdate.model_validate(args.get("fields", {}))
            emp = await EmployeeService(self.db).update_employee(
                str(args["emp_id"]), payload_upd, actor_id=actor_id
            )
            return to_employee_out(emp)

        if tool_name == "get_department_employees":
            items = await EmployeeService(self.db).search_employees(
                department=str(args["department"]), limit=200
            )
            return EmployeeSearchResult(
                items=[to_employee_out(e) for e in items],
                total=len(items),
            )

        if tool_name == "get_employee_count":
            count = await EmployeeService(self.db).get_employee_count(
                department=args.get("department")
            )
            return {"count": count, "department": args.get("department")}

        if tool_name == "apply_leave":
            req = LeaveApplyRequest(
                employee_id=str(args["employee_id"]),
                leave_type=str(args["leave_type"]).upper(),  # type: ignore[arg-type]
                start_date=date.fromisoformat(str(args["start_date"])),
                end_date=date.fromisoformat(str(args["end_date"])),
                reason=args.get("reason"),
            )
            return await LeaveService(self.db).apply_leave(req, actor_user_id=actor_id)

        if tool_name == "get_leave_balance":
            return await LeaveService(self.db).get_leave_balance(str(args["employee_id"]))

        if tool_name == "get_leave_history":
            return await LeaveService(self.db).get_leave_history(
                str(args["employee_id"]), limit=int(args.get("limit", 20))
            )

        if tool_name == "approve_leave":
            return await LeaveService(self.db).approve_leave(
                UUID(str(args["leave_id"])),
                approver_id=args.get("approver_id"),
                actor_user=actor_user,
            )

        if tool_name == "reject_leave":
            return await LeaveService(self.db).reject_leave(
                UUID(str(args["leave_id"])),
                approver_id=args.get("approver_id"),
                actor_user=actor_user,
                note=args.get("note"),
            )

        if tool_name == "get_pending_leaves":
            return await LeaveService(self.db).get_pending_leaves()

        if tool_name == "search_hr_policies":
            return await PolicyService(self.db).search_policies(
                query=str(args["query"]),
                top_k=int(args.get("top_k", 3)),
            )

        if tool_name == "get_onboarding_checklist":
            return await OnboardingService(self.db).get_checklist(str(args["employee_id"]))

        if tool_name == "generate_hr_report":
            return await AnalyticsService(self.db).generate_hr_report(str(args["period"]))

        raise BusinessRuleError(f"Unknown MCP tool '{tool_name}'.")


def get_mcp_client(db: Optional[AsyncSession] = None) -> InProcessMCPClient:
    """Factory returning an InProcessMCPClient bound to the given session."""
    return InProcessMCPClient(db=db)
