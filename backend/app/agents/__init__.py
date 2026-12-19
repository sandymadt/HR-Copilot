"""AI agent orchestration and in-process MCP client package."""

from app.agents.agent import HRAgent
from app.agents.mcp_client import InProcessMCPClient, get_mcp_client

__all__ = ["HRAgent", "InProcessMCPClient", "get_mcp_client"]
