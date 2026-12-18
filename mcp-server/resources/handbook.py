"""HR handbook MCP resources."""

from typing import Any


def register_hr_resources(mcp: Any) -> None:
    """Register read-only HR resources on FastMCP."""

    @mcp.resource("hr://handbook/overview")
    def handbook_overview() -> str:
        """High-level HR handbook summary."""
        return (
            "HR-Copilot Employee Handbook Overview:\n"
            "- Standard PTO: 20 annual leave days + 10 sick days per calendar year.\n"
            "- Hybrid Work: Up to 3 remote workdays per week with manager alignment.\n"
            "- Parental Leave: 16 weeks paid leave for primary and secondary caregivers.\n"
            "- Onboarding: 5-step 30-day compliance, IT, benefits, security, and kickoff checklist."
        )
