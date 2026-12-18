"""MCP leave management tools."""

from typing import Any, Optional

import httpx


async def get_leave_balance(
    api_base_url: str,
    employee_id: Optional[int] = None,
    token: str = "",
) -> list[dict[str, Any]]:
    """Retrieve annual, sick, and parental leave balances."""
    params: dict[str, Any] = {}
    if employee_id is not None:
        params["employee_id"] = employee_id
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{api_base_url}/leaves/balances", params=params, headers=headers
        )
        resp.raise_for_status()
        return resp.json()


async def submit_leave_request(
    api_base_url: str,
    start_date: str,
    end_date: str,
    leave_type: str = "annual",
    reason: str = "",
    employee_id: Optional[int] = None,
    token: str = "",
) -> dict[str, Any]:
    """Submit a new leave request for approval."""
    payload: dict[str, Any] = {
        "leave_type": leave_type,
        "start_date": start_date,
        "end_date": end_date,
        "reason": reason or "Submitted via MCP tool",
    }
    if employee_id is not None:
        payload["employee_id"] = employee_id
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{api_base_url}/leaves", json=payload, headers=headers)
        resp.raise_for_status()
        return resp.json()


def register_leave_tools(mcp: Any, api_base_url: str) -> None:
    """Register leave tools on a FastMCP server instance."""

    @mcp.tool()
    async def mcp_get_leave_balance(
        employee_id: Optional[int] = None, auth_token: str = ""
    ) -> list[dict[str, Any]]:
        """Get remaining PTO / leave balances for an employee."""
        return await get_leave_balance(
            api_base_url=api_base_url, employee_id=employee_id, token=auth_token
        )

    @mcp.tool()
    async def mcp_submit_leave_request(
        start_date: str,
        end_date: str,
        leave_type: str = "annual",
        reason: str = "",
        employee_id: Optional[int] = None,
        auth_token: str = "",
    ) -> dict[str, Any]:
        """Submit a leave request (dates in YYYY-MM-DD)."""
        return await submit_leave_request(
            api_base_url=api_base_url,
            start_date=start_date,
            end_date=end_date,
            leave_type=leave_type,
            reason=reason,
            employee_id=employee_id,
            token=auth_token,
        )
