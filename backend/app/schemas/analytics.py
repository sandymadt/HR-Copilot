"""Pydantic schemas for HR Analytics and Reports."""

from typing import Optional

from pydantic import BaseModel


class DepartmentStats(BaseModel):
    department_id: str
    department_name: str
    headcount: int
    active_count: int
    on_leave_count: int


class AnalyticsOverview(BaseModel):
    total_employees: int
    active_employees: int
    on_leave_employees: int
    terminated_employees: int
    pending_leave_approvals: int
    department_count: int


class LeaveUtilisation(BaseModel):
    period: str
    total_requests: int
    approved_requests: int
    approved_days: int
    pending_requests: int
    rejected_requests: int


class JoiningTrendPoint(BaseModel):
    month: str
    hires: int


class HRReport(BaseModel):
    period: str
    total_employees: int
    employees_on_leave: int
    pending_approvals: int
    dept_counts: dict[str, int]
    top_joining_dept: Optional[str] = None
