"""Pydantic schemas for Onboarding checklists."""

from datetime import date, datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

OnboardingCategory = Literal["DOCUMENTS", "EQUIPMENT", "TRAINING", "ACCESS"]


class OnboardingTaskCreate(BaseModel):
    task_name: str = Field(min_length=2, max_length=255)
    category: OnboardingCategory = "DOCUMENTS"
    due_date: Optional[date] = None
    notes: Optional[str] = None


class OnboardingTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    employee_id: UUID
    task_name: str
    category: str
    due_date: Optional[date] = None
    completed: bool
    completed_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime


class OnboardingChecklist(BaseModel):
    employee_id: UUID
    emp_id: str
    employee_name: str
    total: int
    completed: int
    completion_pct: float
    tasks: list[OnboardingTaskOut]
