"""FastMCP server entry point for HR-Copilot."""

import os

from mcp.server.fastmcp import FastMCP

from prompts.hr_prompts import register_hr_prompts
from resources.handbook import register_hr_resources
from tools.employee_tools import register_employee_tools
from tools.hr_tools import register_hr_tools
from tools.leave_tools import register_leave_tools

BACKEND_API_URL = os.getenv("BACKEND_API_URL", "http://localhost:8000/api/v1").rstrip("/")
MCP_PORT = int(os.getenv("MCP_PORT", "8001"))


def create_mcp_server() -> FastMCP:
    """Create and configure the HR-Copilot FastMCP server."""
    mcp = FastMCP("HR-Copilot-MCP", host="0.0.0.0", port=MCP_PORT)
    register_employee_tools(mcp, BACKEND_API_URL)
    register_leave_tools(mcp, BACKEND_API_URL)
    register_hr_tools(mcp, BACKEND_API_URL)
    register_hr_resources(mcp)
    register_hr_prompts(mcp)
    return mcp


mcp = create_mcp_server()

if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "streamable-http")
    mcp.run(transport=transport)
