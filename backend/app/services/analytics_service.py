"""Async AnalyticsService computing HR KPIs, department stats, and monthly reports."""

from collections import Counter
from datetime import date
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.department import Department
from app.models.employee import Employee
from app.models.leave import LeaveRequest
from app.schemas.analytics import (
    AnalyticsOverview,
    DepartmentStats,
    HRReport,
    JoiningTrendPoint,
    LeaveUtilisation,
)
from app.utils.exceptions import BusinessRuleError


class AnalyticsService:
    """Computes real-time workforce and leave analytics from SQLAlchemy async queries."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_overview(self) -> AnalyticsOverview:
        employees = list((await self.db.scalars(select(Employee))).all())
        pending = int(
            await self.db.scalar(
                select(func.count(LeaveRequest.id)).where(LeaveRequest.status == "PENDING")
            )
            or 0
        )
        dept_count = int(await self.db.scalar(select(func.count(Department.id))) or 0)
        return AnalyticsOverview(
            total_employees=sum(1 for e in employees if e.status != "TERMINATED"),
            active_employees=sum(1 for e in employees if e.status == "ACTIVE"),
            on_leave_employees=sum(1 for e in employees if e.status == "ON_LEAVE"),
            terminated_employees=sum(1 for e in employees if e.status == "TERMINATED"),
            pending_leave_approvals=pending,
            department_count=dept_count,
        )

    async def get_department_breakdown(self) -> list[DepartmentStats]:
        depts = list((await self.db.scalars(select(Department).order_by(Department.name))).all())
        emps = list((await self.db.scalars(select(Employee))).all())
        stats: list[DepartmentStats] = []
        for d in depts:
            d_emps = [e for e in emps if e.department_id == d.id and e.status != "TERMINATED"]
            stats.append(
                DepartmentStats(
                    department_id=str(d.id),
                    department_name=d.name,
                    headcount=len(d_emps),
                    active_count=sum(1 for e in d_emps if e.status == "ACTIVE"),
                    on_leave_count=sum(1 for e in d_emps if e.status == "ON_LEAVE"),
                )
            )
        return stats

    async def get_leave_utilisation(self, period: Optional[str] = None) -> LeaveUtilisation:
        target_period = period or date.today().strftime("%Y-%m")
        if len(target_period) != 7 or target_period[4] != "-":
            raise BusinessRuleError("period must use format YYYY-MM.")

        reqs = list((await self.db.scalars(select(LeaveRequest))).all())
        matching = [r for r in reqs if r.start_date.strftime("%Y-%m") == target_period]
        return LeaveUtilisation(
            period=target_period,
            total_requests=len(matching),
            approved_requests=sum(1 for r in matching if r.status == "APPROVED"),
            approved_days=sum(r.days for r in matching if r.status == "APPROVED"),
            pending_requests=sum(1 for r in matching if r.status == "PENDING"),
            rejected_requests=sum(1 for r in matching if r.status == "REJECTED"),
        )

    async def get_joining_trends(self) -> list[JoiningTrendPoint]:
        emps = list((await self.db.scalars(select(Employee))).all())
        counts: Counter[str] = Counter()
        for e in emps:
            counts[e.joining_date.strftime("%Y-%m")] += 1
        return [
            JoiningTrendPoint(month=m, hires=c) for m, c in sorted(counts.items())[-12:]
        ]

    async def generate_hr_report(self, period: str) -> HRReport:
        if len(period) != 7 or period[4] != "-":
            raise BusinessRuleError("period must use format YYYY-MM.")

        emps = list(
            (
                await self.db.scalars(
                    select(Employee).options(selectinload(Employee.department))
                )
            ).all()
        )
        active_or_leave = [e for e in emps if e.status != "TERMINATED"]
        pending = int(
            await self.db.scalar(
                select(func.count(LeaveRequest.id)).where(LeaveRequest.status == "PENDING")
            )
            or 0
        )

        dept_counts: dict[str, int] = {}
        joining_counts: Counter[str] = Counter()
        for e in active_or_leave:
            dname = e.department.name if e.department else "Unassigned"
            dept_counts[dname] = dept_counts.get(dname, 0) + 1
            if e.joining_date.strftime("%Y-%m") == period:
                joining_counts[dname] += 1

        if not joining_counts and dept_counts:
            top_dept = max(dept_counts.items(), key=lambda item: item[1])[0]
        elif joining_counts:
            top_dept = joining_counts.most_common(1)[0][0]
        else:
            top_dept = None

        return HRReport(
            period=period,
            total_employees=len(active_or_leave),
            employees_on_leave=sum(1 for e in active_or_leave if e.status == "ON_LEAVE"),
            pending_approvals=pending,
            dept_counts=dept_counts,
            top_joining_dept=top_dept,
        )
