"""Pydantic schemas for Employees and Departments."""

from datetime import date, datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

EmployeeStatus = Literal["ACTIVE", "ON_LEAVE", "TERMINATED"]


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: Optional[str] = None


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: Optional[str] = None
    created_at: datetime


class EmployeeCreate(BaseModel):
    emp_id: str = Field(min_length=4, max_length=32, description="Employee code like EMP001")
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    department_id: UUID
    designation: str = Field(default="Associate", min_length=2, max_length=150)
    joining_date: date
    manager_id: Optional[UUID] = None
    user_id: Optional[UUID] = None


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    email: Optional[EmailStr] = None
    department_id: Optional[UUID] = None
    designation: Optional[str] = Field(default=None, min_length=2, max_length=150)
    joining_date: Optional[date] = None
    manager_id: Optional[UUID] = None
    status: Optional[EmployeeStatus] = None


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    emp_id: str
    user_id: Optional[UUID] = None
    full_name: str
    email: EmailStr
    department_id: UUID
    department_name: Optional[str] = None
    designation: str
    joining_date: date
    manager_id: Optional[UUID] = None
    status: str
    created_at: datetime
    updated_at: datetime


class EmployeeSearchResult(BaseModel):
    items: list[EmployeeOut]
    total: int


class EmployeeCountOut(BaseModel):
    count: int
    department: Optional[str] = None
