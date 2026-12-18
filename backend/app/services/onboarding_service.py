"""Onboarding checklist management service."""

from datetime import date, datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.onboarding import OnboardingTask
from app.repositories.employee_repo import EmployeeRepository
from app.schemas.employee import OnboardingTaskCreate, OnboardingTaskUpdate
from app.utils.exceptions import NotFoundError

DEFAULT_ONBOARDING_TEMPLATE = [
    ("Complete I-9 & Tax Withholding Forms", "compliance", "HR Operations", 3),
    ("Provision Laptop, SSO & GitHub Access", "it_setup", "IT Support", 2),
    ("Enroll in Health, Dental & 401(k) Benefits", "benefits", "People Ops", 14),
    ("Complete Security & Code of Conduct Training", "training", "Security Team", 7),
    ("Schedule 30-60-90 Day Kickoff with Manager", "orientation", "Hiring Manager", 5),
]


class OnboardingService:
    """Service layer for employee onboarding tasks."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.emp_repo = EmployeeRepository(db)

    def list_tasks(self, employee_id: Optional[int] = None) -> list[OnboardingTask]:
        stmt = select(OnboardingTask).order_by(OnboardingTask.due_date.asc(), OnboardingTask.id.asc())
        if employee_id is not None:
            stmt = stmt.where(OnboardingTask.employee_id == employee_id)
        return list(self.db.scalars(stmt).all())

    def create_task(self, payload: OnboardingTaskCreate) -> OnboardingTask:
        if not self.emp_repo.get_by_id(payload.employee_id):
            raise NotFoundError("Employee", payload.employee_id)
        task = OnboardingTask(**payload.model_dump())
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def provision_default_checklist(self, employee_id: int) -> list[OnboardingTask]:
        if not self.emp_repo.get_by_id(employee_id):
            raise NotFoundError("Employee", employee_id)
        created: list[OnboardingTask] = []
        today = date.today()
        for title, category, assigned_to, offset_days in DEFAULT_ONBOARDING_TEMPLATE:
            task = OnboardingTask(
                employee_id=employee_id,
                title=title,
                category=category,
                assigned_to=assigned_to,
                due_date=today + timedelta(days=offset_days),
                status="pending",
            )
            self.db.add(task)
            created.append(task)
        self.db.commit()
        for task in created:
            self.db.refresh(task)
        return created

    def update_task(self, task_id: int, payload: OnboardingTaskUpdate) -> OnboardingTask:
        task = self.db.get(OnboardingTask, task_id)
        if not task:
            raise NotFoundError("OnboardingTask", task_id)

        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(task, field, value)

        if updates.get("status") == "completed" and task.completed_at is None:
            task.completed_at = datetime.now(timezone.utc)
        elif updates.get("status") in {"pending", "in_progress"}:
            task.completed_at = None

        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task
