"""Employee, Department, and Onboarding Pydantic schemas."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DepartmentBase(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=2, max_length=20)
    description: Optional[str] = None
    budget: float = Field(default=0.0, ge=0.0)


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentResponse(DepartmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class EmployeeBase(BaseModel):
    employee_code: str = Field(min_length=2, max_length=32)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: Optional[str] = None
    title: str = Field(min_length=2, max_length=150)
    department_id: Optional[int] = None
    manager_id: Optional[int] = None
    employment_type: Literal["full_time", "part_time", "contractor", "intern"] = "full_time"
    status: Literal["active", "on_leave", "terminated"] = "active"
    hire_date: date
    salary: float = Field(default=0.0, ge=0.0)
    location: str = "Remote"


class EmployeeCreate(EmployeeBase):
    user_id: Optional[int] = None


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    title: Optional[str] = Field(default=None, min_length=2, max_length=150)
    department_id: Optional[int] = None
    manager_id: Optional[int] = None
    employment_type: Optional[Literal["full_time", "part_time", "contractor", "intern"]] = None
    status: Optional[Literal["active", "on_leave", "terminated"]] = None
    salary: Optional[float] = Field(default=None, ge=0.0)
    location: Optional[str] = None


class EmployeeResponse(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    department: Optional[DepartmentResponse] = None
    created_at: datetime
    updated_at: datetime


class EmployeeListResponse(BaseModel):
    items: list[EmployeeResponse]
    total: int
    skip: int
    limit: int


class OnboardingTaskCreate(BaseModel):
    employee_id: int
    title: str = Field(min_length=2, max_length=200)
    description: Optional[str] = None
    category: str = "general"
    assigned_to: Optional[str] = None
    due_date: Optional[date] = None


class OnboardingTaskUpdate(BaseModel):
    status: Optional[Literal["pending", "in_progress", "completed"]] = None
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    due_date: Optional[date] = None


class OnboardingTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    title: str
    description: Optional[str] = None
    category: str
    status: str
    assigned_to: Optional[str] = None
    due_date: Optional[date] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
