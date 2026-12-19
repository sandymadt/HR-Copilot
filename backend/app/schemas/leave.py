"""Pydantic schemas for Leave Requests, Balances, and Transactions."""

from datetime import date, datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

LeaveType = Literal["CASUAL", "SICK", "EARNED"]


class LeaveApplyRequest(BaseModel):
    employee_id: str = Field(description="Employee code like EMP001 or UUID")
    leave_type: LeaveType
    start_date: date
    end_date: date
    reason: Optional[str] = Field(default=None, max_length=1000)


class LeaveApproveRequest(BaseModel):
    approver_id: Optional[str] = Field(
        default=None, description="Approver employee code like EMP002 (optional when authenticated)"
    )
    note: Optional[str] = Field(default=None, max_length=500)


class LeaveRejectRequest(BaseModel):
    approver_id: Optional[str] = Field(
        default=None, description="Approver employee code like EMP002 (optional when authenticated)"
    )
    note: Optional[str] = Field(default=None, max_length=500)


class LeaveCancelRequest(BaseModel):
    employee_id: Optional[str] = Field(
        default=None, description="Requesting employee code (optional when authenticated)"
    )
    note: Optional[str] = Field(default=None, max_length=500)


class LeaveOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    employee_id: UUID
    emp_id: Optional[str] = None
    employee_name: Optional[str] = None
    leave_type: str
    start_date: date
    end_date: date
    days: int
    status: str
    reason: Optional[str] = None
    approved_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime


class LeaveBalanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: UUID
    emp_id: str
    year: int
    casual_total: int
    casual_used: int
    casual_remaining: int
    sick_total: int
    sick_used: int
    sick_remaining: int
    earned_total: int
    earned_used: int
    earned_remaining: int
