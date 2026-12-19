"""Standalone FastMCP server exposing all 15 HR Copilot tools over stdio."""

import sys
from pathlib import Path

# Ensure both repo/backend and mcp-server are importable regardless of cwd
MCP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = MCP_DIR.parent / "backend"
for path_str in (str(MCP_DIR), str(BACKEND_DIR)):
    if path_str not in sys.path:
        sys.path.insert(0, path_str)

from mcp.server.fastmcp import FastMCP  # noqa: E402
from service_client import get_session  # noqa: E402
from tools.employee_tools import register_employee_tools  # noqa: E402
from tools.hr_tools import register_hr_tools  # noqa: E402
from tools.leave_tools import register_leave_tools  # noqa: E402

from app.utils.logging import configure_logging  # noqa: E402


def create_mcp_server() -> FastMCP:
    """Create and configure FastMCP with all 15 HR tools."""
    mcp = FastMCP(name="hr-copilot-mcp")
    register_employee_tools(mcp, get_session)
    register_leave_tools(mcp, get_session)
    register_hr_tools(mcp, get_session)
    return mcp


mcp = create_mcp_server()

if __name__ == "__main__":
    configure_logging()
    mcp.run(transport="stdio")
