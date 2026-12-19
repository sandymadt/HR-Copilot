"""Onboarding Checklist REST routes."""

from typing import Union
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RoleGuard, get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.onboarding import (
    OnboardingChecklist,
    OnboardingTaskCreate,
    OnboardingTaskOut,
)
from app.security.rbac import has_min_role
from app.services.employee_service import EmployeeService
from app.services.onboarding_service import OnboardingService
from app.utils.exceptions import UnauthorizedActionError

router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


@router.get("/{employee_id}", response_model=OnboardingChecklist)
async def get_onboarding_checklist(
    employee_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OnboardingChecklist:
    if not has_min_role(current_user, "HR_EXECUTIVE"):
        own = await EmployeeService(db).get_employee_by_user_id(current_user.id)
        if not own or own.emp_id.upper() != employee_id.strip().upper():
            raise UnauthorizedActionError("Employees can only view their own onboarding checklist.")
    return await OnboardingService(db).get_checklist(employee_id)


@router.post(
    "/{employee_id}/tasks",
    response_model=list[OnboardingTaskOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_onboarding_tasks(
    employee_id: str,
    payload: Union[OnboardingTaskCreate, list[OnboardingTaskCreate]],
    current_user: User = Depends(RoleGuard("HR_EXECUTIVE")),
    db: AsyncSession = Depends(get_db),
) -> list[OnboardingTaskOut]:
    items = payload if isinstance(payload, list) else [payload]
    return await OnboardingService(db).create_tasks(
        employee_id, items, actor_id=current_user.id
    )


@router.post("/tasks/{task_id}/complete", response_model=OnboardingTaskOut)
async def complete_onboarding_task(
    task_id: UUID,
    current_user: User = Depends(RoleGuard("HR_EXECUTIVE")),
    db: AsyncSession = Depends(get_db),
) -> OnboardingTaskOut:
    return await OnboardingService(db).complete_task(task_id, actor_id=current_user.id)
