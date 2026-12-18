"""MCP tools for HR policies, analytics, and onboarding."""

from typing import Any, Optional

import httpx


async def search_hr_policies(
    api_base_url: str,
    query: str,
    top_k: int = 3,
    token: str = "",
) -> list[dict[str, Any]]:
    """Search company HR policies using the backend RAG endpoint."""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{api_base_url}/policies/search",
            params={"q": query, "top_k": top_k},
            headers=headers,
        )
        resp.raise_for_status()
        return resp.json()


async def get_hr_analytics(api_base_url: str, token: str = "") -> dict[str, Any]:
    """Retrieve workforce headcount, department breakdown, and leave trends."""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{api_base_url}/analytics/overview", headers=headers)
        resp.raise_for_status()
        return resp.json()


async def get_onboarding_tasks(
    api_base_url: str,
    employee_id: Optional[int] = None,
    token: str = "",
) -> list[dict[str, Any]]:
    """List onboarding tasks for an employee or the entire organization."""
    params: dict[str, Any] = {}
    if employee_id is not None:
        params["employee_id"] = employee_id
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{api_base_url}/onboarding/tasks", params=params, headers=headers
        )
        resp.raise_for_status()
        return resp.json()


def register_hr_tools(mcp: Any, api_base_url: str) -> None:
    """Register HR policy, analytics, and onboarding tools on FastMCP."""

    @mcp.tool()
    async def mcp_search_hr_policies(
        query: str, top_k: int = 3, auth_token: str = ""
    ) -> list[dict[str, Any]]:
        """Search company HR policies and employee handbook."""
        return await search_hr_policies(
            api_base_url=api_base_url, query=query, top_k=top_k, token=auth_token
        )

    @mcp.tool()
    async def mcp_get_hr_analytics(auth_token: str = "") -> dict[str, Any]:
        """Get current HR headcount metrics and department breakdowns."""
        return await get_hr_analytics(api_base_url=api_base_url, token=auth_token)

    @mcp.tool()
    async def mcp_get_onboarding_tasks(
        employee_id: Optional[int] = None, auth_token: str = ""
    ) -> list[dict[str, Any]]:
        """Fetch onboarding checklist items for a new hire."""
        return await get_onboarding_tasks(
            api_base_url=api_base_url, employee_id=employee_id, token=auth_token
        )
