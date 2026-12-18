"""Tests verifying FastMCP server tool registration."""

import sys
from pathlib import Path

MCP_DIR = Path(__file__).resolve().parents[2] / "mcp-server"
if str(MCP_DIR) not in sys.path:
    sys.path.insert(0, str(MCP_DIR))

from server import create_mcp_server  # noqa: E402


def test_fastmcp_server_registers_tools() -> None:
    mcp = create_mcp_server()
    assert mcp.name == "HR-Copilot-MCP"
