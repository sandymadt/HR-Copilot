"""MCP tool client integration tests."""

import pytest

from app.agents.mcp_client import MCPToolClient


@pytest.mark.asyncio
async def test_mcp_client_search_employees_and_policies(db_session, seeded_data) -> None:
    mcp = MCPToolClient(db_session)

    emp_res = await mcp.call_tool("search_employees", {"query": "Employee"})
    assert emp_res.success is True
    assert emp_res.result["total"] == 1

    policy_res = await mcp.call_tool("search_hr_policies", {"query": "remote work"})
    assert policy_res.success is True
    assert len(policy_res.result["matches"]) >= 1
    assert policy_res.result["matches"][0]["title"] == "Remote Work Policy"


@pytest.mark.asyncio
async def test_mcp_client_get_leave_balance(db_session, seeded_data) -> None:
    mcp = MCPToolClient(db_session)
    emp_id = seeded_data["employee"].id

    res = await mcp.call_tool("get_leave_balance", {"employee_id": emp_id})
    assert res.success is True
    assert res.result["balances"][0]["remaining_days"] == 18.0
