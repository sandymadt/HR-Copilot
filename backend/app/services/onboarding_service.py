"""Async OnboardingService for new-hire checklists and completion tracking."""

from datetime import date, datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import Employee
from app.models.onboarding import OnboardingTask
from app.repositories.employee_repo import EmployeeRepository
from app.schemas.onboarding import (
    OnboardingChecklist,
    OnboardingTaskCreate,
    OnboardingTaskOut,
)
from app.security.audit import log_audit
from app.utils.exceptions import NotFoundError

DEFAULT_DEPARTMENT_TASKS: dict[str, list[tuple[str, str, int]]] = {
    "Engineering": [
        ("Submit I-9 & payroll tax forms", "DOCUMENTS", 2),
        ("Set up developer workstation & SSH keys", "EQUIPMENT", 3),
        ("Provision GitHub, AWS & CI/CD access", "ACCESS", 3),
        ("Complete secure coding & SOC2 training", "TRAINING", 7),
    ],
    "DEFAULT": [
        ("Submit signed offer, I-9 & tax forms", "DOCUMENTS", 2),
        ("Provision laptop & corporate email", "EQUIPMENT", 2),
        ("Enable SSO & HR portal access", "ACCESS", 3),
        ("Complete workplace & compliance training", "TRAINING", 7),
    ],
}


class OnboardingService:
    """Manages employee onboarding checklists and task completion."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.emp_repo = EmployeeRepository(db)

    async def _resolve_employee(self, identifier: str) -> Employee:
        clean = identifier.strip()
        try:
            emp = await self.emp_repo.get_by_id(UUID(clean))
        except ValueError:
            emp = await self.emp_repo.get_by_emp_id(clean)
        if not emp:
            raise NotFoundError(f"Employee '{identifier}' not found.")
        return emp

    async def get_checklist(
        self, employee_identifier: str, auto_provision: bool = True
    ) -> OnboardingChecklist:
        emp = await self._resolve_employee(employee_identifier)
        stmt = (
            select(OnboardingTask)
            .where(OnboardingTask.employee_id == emp.id)
            .order_by(OnboardingTask.created_at.asc())
        )
        tasks = list((await self.db.scalars(stmt)).all())

        if not tasks and auto_provision:
            dept_name = emp.department.name if emp.department else "DEFAULT"
            template = DEFAULT_DEPARTMENT_TASKS.get(dept_name, DEFAULT_DEPARTMENT_TASKS["DEFAULT"])
            today = date.today()
            for task_name, category, offset in template:
                t = OnboardingTask(
                    employee_id=emp.id,
                    task_name=task_name,
                    category=category,
                    due_date=today + timedelta(days=offset),
                    completed=False,
                )
                self.db.add(t)
                tasks.append(t)
            await self.db.commit()
            for t in tasks:
                await self.db.refresh(t)

        total = len(tasks)
        completed = sum(1 for t in tasks if t.completed)
        pct = round((completed / total) * 100.0, 1) if total > 0 else 0.0
        return OnboardingChecklist(
            employee_id=emp.id,
            emp_id=emp.emp_id,
            employee_name=emp.full_name,
            total=total,
            completed=completed,
            completion_pct=pct,
            tasks=[OnboardingTaskOut.model_validate(t) for t in tasks],
        )

    async def create_tasks(
        self,
        employee_identifier: str,
        items: list[OnboardingTaskCreate],
        actor_id: Optional[UUID] = None,
    ) -> list[OnboardingTaskOut]:
        emp = await self._resolve_employee(employee_identifier)
        created: list[OnboardingTask] = []
        for item in items:
            t = OnboardingTask(
                employee_id=emp.id,
                task_name=item.task_name,
                category=item.category,
                due_date=item.due_date,
                notes=item.notes,
                completed=False,
            )
            self.db.add(t)
            created.append(t)
        await self.db.flush()
        await log_audit(
            self.db,
            actor_id=actor_id,
            action="onboarding.create_tasks",
            entity_type="employee",
            entity_id=emp.emp_id,
            details={"count": len(created)},
        )
        await self.db.commit()
        for t in created:
            await self.db.refresh(t)
        return [OnboardingTaskOut.model_validate(t) for t in created]

    async def complete_task(
        self, task_id: UUID, actor_id: Optional[UUID] = None
    ) -> OnboardingTaskOut:
        task = await self.db.get(OnboardingTask, task_id)
        if not task:
            raise NotFoundError(f"OnboardingTask '{task_id}' not found.")
        task.completed = True
        task.completed_at = datetime.now(timezone.utc)
        await log_audit(
            self.db,
            actor_id=actor_id,
            action="onboarding.complete_task",
            entity_type="onboarding_task",
            entity_id=str(task.id),
        )
        await self.db.commit()
        await self.db.refresh(task)
        return OnboardingTaskOut.model_validate(task)
