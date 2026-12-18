"""MCP employee directory tools."""

from typing import Any, Optional

import httpx


async def search_employees(
    api_base_url: str,
    token: str = "",
    query: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 10,
) -> dict[str, Any]:
    """Search employees by name, email, title, or status via HR-Copilot API."""
    params: dict[str, Any] = {"limit": limit}
    if query:
        params["q"] = query
    if status:
        params["status"] = status

    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{api_base_url}/employees", params=params, headers=headers)
        resp.raise_for_status()
        return resp.json()


async def get_employee_profile(
    api_base_url: str,
    employee_id: int,
    token: str = "",
) -> dict[str, Any]:
    """Fetch full employee profile by employee_id."""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{api_base_url}/employees/{employee_id}", headers=headers)
        resp.raise_for_status()
        return resp.json()


def register_employee_tools(mcp: Any, api_base_url: str) -> None:
    """Register employee tools on a FastMCP server instance."""

    @mcp.tool()
    async def mcp_search_employees(
        query: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 10,
        auth_token: str = "",
    ) -> dict[str, Any]:
        """Search the HR employee directory by keyword or employment status."""
        return await search_employees(
            api_base_url=api_base_url,
            token=auth_token,
            query=query,
            status=status,
            limit=limit,
        )

    @mcp.tool()
    async def mcp_get_employee(employee_id: int, auth_token: str = "") -> dict[str, Any]:
        """Retrieve detailed profile information for a single employee."""
        return await get_employee_profile(
            api_base_url=api_base_url,
            employee_id=employee_id,
            token=auth_token,
        )
