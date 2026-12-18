"""HR Analytics Pydantic schemas."""

from pydantic import BaseModel


class HeadcountMetric(BaseModel):
    total_employees: int
    active_employees: int
    on_leave_employees: int
    pending_leave_requests: int
    new_hires_last_30_days: int
    average_tenure_months: float
    onboarding_completion_rate: float


class DepartmentBreakdown(BaseModel):
    department_id: int
    department_name: str
    department_code: str
    headcount: int
    avg_salary: float
    budget: float


class LeaveTrendPoint(BaseModel):
    month: str
    approved_days: float
    pending_requests: int
    rejected_requests: int


class AnalyticsOverviewResponse(BaseModel):
    metrics: HeadcountMetric
    departments: list[DepartmentBreakdown]
    leave_trends: list[LeaveTrendPoint]
