"""Shared pytest fixtures using an isolated SQLite test database."""

from collections.abc import Generator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.models  # noqa: F401
from app.database import Base, get_db
from app.main import create_app
from app.models.department import Department
from app.models.employee import Employee
from app.models.hr_policy import HRPolicy
from app.models.leave import LeaveBalance
from app.models.user import User
from app.security.jwt import create_access_token
from app.security.password import hash_password


@pytest.fixture()
def db_session(tmp_path) -> Generator[Session, None, None]:
    db_file = tmp_path / "test_hr.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def seeded_data(db_session: Session) -> dict[str, object]:
    admin = User(
        email="admin@test.dev",
        hashed_password=hash_password("Admin@123"),
        full_name="Test Admin",
        role="admin",
        is_active=True,
    )
    emp_user = User(
        email="emp@test.dev",
        hashed_password=hash_password("Employee@123"),
        full_name="Test Employee",
        role="employee",
        is_active=True,
    )
    db_session.add_all([admin, emp_user])
    db_session.flush()

    dept = Department(name="Engineering", code="ENG", budget=1000000.0)
    db_session.add(dept)
    db_session.flush()

    emp = Employee(
        user_id=emp_user.id,
        employee_code="EMP-100",
        first_name="Test",
        last_name="Employee",
        email="emp@test.dev",
        title="Software Engineer",
        department_id=dept.id,
        employment_type="full_time",
        status="active",
        hire_date=date(2025, 1, 15),
        salary=120000.0,
        location="Remote",
    )
    db_session.add(emp)
    db_session.flush()

    bal = LeaveBalance(
        employee_id=emp.id,
        leave_type="annual",
        year=date.today().year,
        total_days=20.0,
        used_days=2.0,
    )
    policy = HRPolicy(
        title="Remote Work Policy",
        slug="remote-work-policy",
        category="Workplace",
        summary="Employees may work remotely up to 3 days per week.",
        content="Hybrid employees work remotely 3 days per week and receive a home office stipend.",
        version="1.0",
    )
    db_session.add_all([bal, policy])
    db_session.commit()

    return {
        "admin": admin,
        "employee_user": emp_user,
        "employee": emp,
        "department": dept,
        "admin_token": create_access_token(admin.id, admin.role),
        "employee_token": create_access_token(emp_user.id, emp_user.role),
    }


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    app = create_app()

    def _override_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as test_client:
        yield test_client
