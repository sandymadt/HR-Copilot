"""MCP Tools 13-15: Policy RAG search, Onboarding checklist, and HR Reports."""

import logging
from typing import Annotated, Any, Callable

from pydantic import Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.analytics import HRReport
from app.schemas.onboarding import OnboardingChecklist
from app.schemas.policy import PolicyResult
from app.services.analytics_service import AnalyticsService
from app.services.onboarding_service import OnboardingService
from app.services.policy_service import PolicyService

logger = logging.getLogger(__name__)


async def search_hr_policies_tool(
    db: AsyncSession, query: str, top_k: int = 3
) -> list[PolicyResult]:
    """Search HR policy chunks using semantic + keyword RAG."""
    return await PolicyService(db).search_policies(query=query, top_k=top_k)


async def get_onboarding_checklist_tool(
    db: AsyncSession, employee_id: str
) -> OnboardingChecklist:
    """Get onboarding checklist items and completion percentage for an employee."""
    return await OnboardingService(db).get_checklist(employee_id)


async def generate_hr_report_tool(db: AsyncSession, period: str) -> HRReport:
    """Generate an HR monthly summary report for period YYYY-MM."""
    return await AnalyticsService(db).generate_hr_report(period=period)


def register_hr_tools(mcp: Any, session_provider: Callable[[], Any]) -> None:
    """Register HR MCP tools 13-15 onto FastMCP."""

    @mcp.tool()
    async def search_hr_policies(
        query: Annotated[str, Field(description="Policy question or search terms")],
        top_k: Annotated[int, Field(ge=1, le=10, description="Max chunks to return")] = 3,
    ) -> list[PolicyResult]:
        """Search uploaded HR policies; returns [] when knowledge base is empty."""
        logger.info("MCP tool search_hr_policies(%s)", query)
        async with session_provider() as db:
            return await search_hr_policies_tool(db, query=query, top_k=top_k)

    @mcp.tool()
    async def get_onboarding_checklist(
        employee_id: Annotated[str, Field(description="Employee ID code such as EMP024")],
    ) -> OnboardingChecklist:
        """Return onboarding checklist tasks and completion percentage for an employee."""
        logger.info("MCP tool get_onboarding_checklist(%s)", employee_id)
        async with session_provider() as db:
            return await get_onboarding_checklist_tool(db, employee_id=employee_id)

    @mcp.tool()
    async def generate_hr_report(
        period: Annotated[str, Field(description="Reporting month in YYYY-MM format")],
    ) -> HRReport:
        """Generate a monthly HR summary including headcount, leaves, and top joining dept."""
        logger.info("MCP tool generate_hr_report(%s)", period)
        async with session_provider() as db:
            return await generate_hr_report_tool(db, period=period)
