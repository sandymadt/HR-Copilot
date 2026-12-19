"""Phase 2 tests: portable ORM models, repositories, and idempotent seed script."""

import sys
from pathlib import Path

from sqlalchemy import func, select

from app.models import Department, Employee, LeaveBalance, LeaveRequest, OnboardingTask, User

DATABASE_DIR = Path(__file__).resolve().parents[2] / "database"
if str(DATABASE_DIR) not in sys.path:
    sys.path.insert(0, str(DATABASE_DIR))

from seed import seed_session  # noqa: E402


async def test_seed_populates_all_entities_idempotently(db_session) -> None:
    first_run = await seed_session(db_session)
    assert first_run is True

    second_run = await seed_session(db_session)
    assert second_run is False

    dept_count = await db_session.scalar(select(func.count(Department.id)))
    emp_count = await db_session.scalar(select(func.count(Employee.id)))
    user_count = await db_session.scalar(select(func.count(User.id)))
    bal_count = await db_session.scalar(select(func.count(LeaveBalance.id)))
    req_count = await db_session.scalar(select(func.count(LeaveRequest.id)))
    task_count = await db_session.scalar(select(func.count(OnboardingTask.id)))

    assert dept_count == 6
    assert emp_count == 24
    assert user_count == 4
    assert bal_count == 24
    assert req_count == 2
    assert task_count == 4
