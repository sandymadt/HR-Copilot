"""MCP client that invokes FastMCP server tools with in-process service fallback."""

import logging
from datetime import date
from typing import Any, Optional

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.schemas.ai import ToolExecutionResult
from app.schemas.leave import LeaveRequestCreate
from app.services.analytics_service import AnalyticsService
from app.services.employee_service import EmployeeService
from app.services.leave_service import LeaveService
from app.services.onboarding_service import OnboardingService
from app.services.policy_service import PolicyService

logger = logging.getLogger(__name__)


class MCPToolClient:
    """Invokes HR tools via FastMCP HTTP endpoint or local service fallback."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    async def call_tool(
        self, tool_name: str, arguments: Optional[dict[str, Any]] = None
    ) -> ToolExecutionResult:
        args = arguments or {}

        # Try remote FastMCP HTTP endpoint first if configured
        if not self.settings.mcp_use_inprocess_fallback:
            try:
                async with httpx.AsyncClient(timeout=8.0) as client:
                    resp = await client.post(
                        f"{self.settings.mcp_server_url.rstrip('/')}/tools/{tool_name}",
                        json={"arguments": args},
                    )
                    if resp.status_code == 200:
                        return ToolExecutionResult(
                            tool_name=tool_name,
                            arguments=args,
                            result=resp.json(),
                            success=True,
                        )
            except Exception as exc:
                logger.warning("Remote MCP server call failed (%s); falling back.", exc)

        # In-process deterministic execution sharing identical service layer
        try:
            result = self._execute_local(tool_name, args)
            return ToolExecutionResult(
                tool_name=tool_name,
                arguments=args,
                result=result,
                success=True,
            )
        except Exception as exc:
            return ToolExecutionResult(
                tool_name=tool_name,
                arguments=args,
                result={"error": str(exc)},
                success=False,
            )

    def _execute_local(self, tool_name: str, args: dict[str, Any]) -> Any:
        if tool_name == "search_employees":
            items, total = EmployeeService(self.db).search_employees(
                query=args.get("query"),
                status=args.get("status"),
                limit=int(args.get("limit", 5)),
            )
            return {
                "total": total,
                "employees": [
                    {
                        "id": e.id,
                        "employee_code": e.employee_code,
                        "name": e.full_name,
                        "email": e.email,
                        "title": e.title,
                        "department": e.department.name if e.department else None,
                        "status": e.status,
                        "location": e.location,
                    }
                    for e in items
                ],
            }

        if tool_name == "get_leave_balance":
            emp_id = int(args["employee_id"])
            balances = LeaveService(self.db).get_balances(emp_id)
            return {
                "employee_id": emp_id,
                "balances": [
                    {
                        "leave_type": b.leave_type,
                        "year": b.year,
                        "total_days": b.total_days,
                        "used_days": b.used_days,
                        "remaining_days": b.remaining_days,
                    }
                    for b in balances
                ],
            }

        if tool_name == "list_leave_requests":
            reqs = LeaveService(self.db).list_requests(
                employee_id=args.get("employee_id"),
                status=args.get("status"),
                limit=10,
            )
            return {
                "requests": [
                    {
                        "id": r.id,
                        "employee_id": r.employee_id,
                        "leave_type": r.leave_type,
                        "start_date": str(r.start_date),
                        "end_date": str(r.end_date),
                        "days_count": r.days_count,
                        "status": r.status,
                    }
                    for r in reqs
                ]
            }

        if tool_name == "submit_leave_request":
            emp_id = int(args["employee_id"])
            payload = LeaveRequestCreate(
                employee_id=emp_id,
                leave_type=args.get("leave_type", "annual"),
                start_date=date.fromisoformat(args["start_date"]),
                end_date=date.fromisoformat(args["end_date"]),
                reason=args.get("reason", "Requested via HR-Copilot"),
            )
            created = LeaveService(self.db).create_request(emp_id, payload)
            return {
                "id": created.id,
                "status": created.status,
                "days_count": created.days_count,
                "start_date": str(created.start_date),
                "end_date": str(created.end_date),
            }

        if tool_name == "search_hr_policies":
            results = PolicyService(self.db).search_policies(
                query=str(args.get("query", "")),
                top_k=int(args.get("top_k", 3)),
            )
            return {
                "matches": [
                    {
                        "title": r.policy.title,
                        "category": r.policy.category,
                        "score": r.score,
                        "snippet": r.snippet,
                        "summary": r.policy.summary,
                    }
                    for r in results
                ]
            }

        if tool_name == "get_hr_analytics":
            overview = AnalyticsService(self.db).get_overview()
            return overview.model_dump()

        if tool_name == "get_onboarding_tasks":
            tasks = OnboardingService(self.db).list_tasks(
                employee_id=args.get("employee_id")
            )
            return {
                "tasks": [
                    {
                        "id": t.id,
                        "employee_id": t.employee_id,
                        "title": t.title,
                        "category": t.category,
                        "status": t.status,
                        "due_date": str(t.due_date) if t.due_date else None,
                    }
                    for t in tasks[:10]
                ]
            }

        raise ValueError(f"Unknown MCP tool: {tool_name}")
