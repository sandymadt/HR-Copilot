"""Analytics REST routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RoleGuard
from app.database import get_db
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsOverview,
    DepartmentStats,
    JoiningTrendPoint,
    LeaveUtilisation,
)
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
async def get_overview(
    _user: User = Depends(RoleGuard("HR_EXECUTIVE")),
    db: AsyncSession = Depends(get_db),
) -> AnalyticsOverview:
    return await AnalyticsService(db).get_overview()


@router.get("/departments", response_model=list[DepartmentStats])
async def get_departments(
    _user: User = Depends(RoleGuard("HR_EXECUTIVE")),
    db: AsyncSession = Depends(get_db),
) -> list[DepartmentStats]:
    return await AnalyticsService(db).get_department_breakdown()


@router.get("/leaves", response_model=LeaveUtilisation)
async def get_leave_utilisation(
    period: Optional[str] = Query(default=None, description="Month YYYY-MM"),
    _user: User = Depends(RoleGuard("HR_EXECUTIVE")),
    db: AsyncSession = Depends(get_db),
) -> LeaveUtilisation:
    return await AnalyticsService(db).get_leave_utilisation(period=period)


@router.get("/joining-trends", response_model=list[JoiningTrendPoint])
async def get_joining_trends(
    _user: User = Depends(RoleGuard("HR_EXECUTIVE")),
    db: AsyncSession = Depends(get_db),
) -> list[JoiningTrendPoint]:
    return await AnalyticsService(db).get_joining_trends()
