"""Reusable MCP prompt templates for HR workflows."""

from typing import Any


def register_hr_prompts(mcp: Any) -> None:
    """Register HR prompt templates on FastMCP."""

    @mcp.prompt()
    def leave_request_assistant(employee_name: str, dates: str) -> str:
        """Prompt template to check policy compliance and leave balance before booking."""
        return (
            f"Check leave balances for {employee_name}, verify there are no policy conflicts "
            f"for {dates}, and summarize remaining PTO after the requested time off."
        )

    @mcp.prompt()
    def onboarding_welcome_brief(employee_name: str, department: str) -> str:
        """Prompt template for generating a new-hire welcome summary."""
        return (
            f"Prepare a welcoming Week-1 onboarding summary for {employee_name} joining "
            f"{department}, highlighting IT setup, compliance forms, and manager kickoff."
        )
