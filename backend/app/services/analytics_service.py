"""HR Analytics aggregation service."""

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.department import Department
from app.models.employee import Employee
from app.models.leave import LeaveRequest
from app.models.onboarding import OnboardingTask
from app.redis_client import get_redis_client
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    DepartmentBreakdown,
    HeadcountMetric,
    LeaveTrendPoint,
)


class AnalyticsService:
    """Computes workforce metrics, department breakdowns, and leave trends."""

    CACHE_KEY = "analytics:overview:v1"

    def __init__(self, db: Session) -> None:
        self.db = db
        self.cache = get_redis_client()

    def get_overview(self, bypass_cache: bool = False) -> AnalyticsOverviewResponse:
        if not bypass_cache:
            cached = self.cache.get_json(self.CACHE_KEY)
            if cached:
                return AnalyticsOverviewResponse.model_validate(cached)

        today = date.today()
        thirty_days_ago = today - timedelta(days=30)

        employees = list(self.db.scalars(select(Employee)).all())
        total_employees = len(employees)
        active_employees = sum(1 for e in employees if e.status == "active")
        on_leave_employees = sum(1 for e in employees if e.status == "on_leave")
        new_hires = sum(1 for e in employees if e.hire_date >= thirty_days_ago)

        if employees:
            total_days = sum(max(0, (today - e.hire_date).days) for e in employees)
            avg_tenure_months = round((total_days / len(employees)) / 30.44, 1)
        else:
            avg_tenure_months = 0.0

        pending_leaves = int(
            self.db.scalar(
                select(func.count(LeaveRequest.id)).where(LeaveRequest.status == "pending")
            )
            or 0
        )

        total_tasks = int(self.db.scalar(select(func.count(OnboardingTask.id))) or 0)
        completed_tasks = int(
            self.db.scalar(
                select(func.count(OnboardingTask.id)).where(OnboardingTask.status == "completed")
            )
            or 0
        )
        onboarding_rate = round((completed_tasks / total_tasks) * 100.0, 1) if total_tasks else 100.0

        metrics = HeadcountMetric(
            total_employees=total_employees,
            active_employees=active_employees,
            on_leave_employees=on_leave_employees,
            pending_leave_requests=pending_leaves,
            new_hires_last_30_days=new_hires,
            average_tenure_months=avg_tenure_months,
            onboarding_completion_rate=onboarding_rate,
        )

        # Department breakdown
        departments = list(self.db.scalars(select(Department).order_by(Department.name)).all())
        dept_breakdowns: list[DepartmentBreakdown] = []
        for dept in departments:
            dept_emps = [e for e in employees if e.department_id == dept.id]
            avg_salary = (
                round(sum(e.salary for e in dept_emps) / len(dept_emps), 2) if dept_emps else 0.0
            )
            dept_breakdowns.append(
                DepartmentBreakdown(
                    department_id=dept.id,
                    department_name=dept.name,
                    department_code=dept.code,
                    headcount=len(dept_emps),
                    avg_salary=avg_salary,
                    budget=dept.budget,
                )
            )

        # Leave trends grouped by YYYY-MM
        leave_requests = list(self.db.scalars(select(LeaveRequest)).all())
        monthly: dict[str, dict[str, float | int]] = {}
        for req in leave_requests:
            key = req.start_date.strftime("%Y-%m")
            bucket = monthly.setdefault(
                key, {"approved_days": 0.0, "pending_requests": 0, "rejected_requests": 0}
            )
            if req.status == "approved":
                bucket["approved_days"] = float(bucket["approved_days"]) + req.days_count
            elif req.status == "pending":
                bucket["pending_requests"] = int(bucket["pending_requests"]) + 1
            elif req.status == "rejected":
                bucket["rejected_requests"] = int(bucket["rejected_requests"]) + 1

        trends = [
            LeaveTrendPoint(
                month=month,
                approved_days=float(vals["approved_days"]),
                pending_requests=int(vals["pending_requests"]),
                rejected_requests=int(vals["rejected_requests"]),
            )
            for month, vals in sorted(monthly.items())
        ]

        overview = AnalyticsOverviewResponse(
            metrics=metrics,
            departments=dept_breakdowns,
            leave_trends=trends,
        )
        self.cache.set_json(self.CACHE_KEY, overview.model_dump(), ttl_seconds=120)
        return overview
