"""Leave management Pydantic schemas."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

LeaveType = Literal["annual", "sick", "parental", "unpaid"]


class LeaveBalanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    leave_type: str
    year: int
    total_days: float
    used_days: float
    remaining_days: float


class LeaveRequestCreate(BaseModel):
    employee_id: Optional[int] = None
    leave_type: LeaveType = "annual"
    start_date: date
    end_date: date
    reason: Optional[str] = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_dates(self) -> "LeaveRequestCreate":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class LeaveReviewRequest(BaseModel):
    status: Literal["approved", "rejected", "cancelled"]
    comment: Optional[str] = Field(default=None, max_length=500)


class LeaveRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    leave_type: str
    start_date: date
    end_date: date
    days_count: float
    reason: Optional[str] = None
    status: str
    reviewed_by: Optional[int] = None
    reviewer_comment: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    employee_name: Optional[str] = None
