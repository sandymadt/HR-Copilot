"""Idempotent synthetic seed script for HR-Copilot."""

import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

import app.models  # noqa: E402, F401
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models.department import Department  # noqa: E402
from app.models.employee import Employee  # noqa: E402
from app.models.hr_policy import HRPolicy  # noqa: E402
from app.models.leave import LeaveBalance, LeaveRequest  # noqa: E402
from app.models.onboarding import OnboardingTask  # noqa: E402
from app.models.user import User  # noqa: E402
from app.security.password import hash_password  # noqa: E402


def seed_database() -> None:
    """Populate synthetic demo data if the database is empty."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.scalar(select(User.id).limit(1)) is not None:
            print("Database already seeded; skipping.")
            return

        # 1. Users
        users = [
            User(
                email="admin@hrcopilot.dev",
                hashed_password=hash_password("Admin@123"),
                full_name="Maya Lin",
                role="admin",
                is_active=True,
            ),
            User(
                email="hr@hrcopilot.dev",
                hashed_password=hash_password("HrManager@123"),
                full_name="Jordan Patel",
                role="hr_manager",
                is_active=True,
            ),
            User(
                email="manager@hrcopilot.dev",
                hashed_password=hash_password("Manager@123"),
                full_name="Elena Rostova",
                role="manager",
                is_active=True,
            ),
            User(
                email="alex@hrcopilot.dev",
                hashed_password=hash_password("Employee@123"),
                full_name="Alex Rivera",
                role="employee",
                is_active=True,
            ),
        ]
        db.add_all(users)
        db.flush()

        # 2. Departments
        departments = [
            Department(name="Engineering", code="ENG", description="Product & Platform Engineering", budget=2400000.0),
            Department(name="People & Culture", code="HR", description="Human Resources & Talent", budget=650000.0),
            Department(name="Product", code="PROD", description="Product Management & Design", budget=950000.0),
            Department(name="Sales & GTM", code="GTM", description="Enterprise Sales & Marketing", budget=1350000.0),
            Department(name="Finance & Ops", code="FIN", description="Finance, Legal & Operations", budget=780000.0),
        ]
        db.add_all(departments)
        db.flush()

        dept_by_code = {d.code: d.id for d in departments}

        # 3. Employees
        today = date.today()
        employees = [
            Employee(
                user_id=users[0].id,
                employee_code="EMP-001",
                first_name="Maya",
                last_name="Lin",
                email="admin@hrcopilot.dev",
                phone="+1-415-555-0101",
                title="VP of Operations",
                department_id=dept_by_code["FIN"],
                employment_type="full_time",
                status="active",
                hire_date=today - timedelta(days=920),
                salary=185000.0,
                location="San Francisco, CA",
            ),
            Employee(
                user_id=users[1].id,
                employee_code="EMP-002",
                first_name="Jordan",
                last_name="Patel",
                email="hr@hrcopilot.dev",
                phone="+1-415-555-0102",
                title="Head of People",
                department_id=dept_by_code["HR"],
                employment_type="full_time",
                status="active",
                hire_date=today - timedelta(days=740),
                salary=158000.0,
                location="New York, NY",
            ),
            Employee(
                user_id=users[2].id,
                employee_code="EMP-003",
                first_name="Elena",
                last_name="Rostova",
                email="manager@hrcopilot.dev",
                phone="+1-415-555-0103",
                title="Engineering Manager",
                department_id=dept_by_code["ENG"],
                employment_type="full_time",
                status="active",
                hire_date=today - timedelta(days=610),
                salary=175000.0,
                location="Seattle, WA",
            ),
            Employee(
                user_id=users[3].id,
                employee_code="EMP-004",
                first_name="Alex",
                last_name="Rivera",
                email="alex@hrcopilot.dev",
                phone="+1-415-555-0104",
                title="Senior Backend Engineer",
                department_id=dept_by_code["ENG"],
                employment_type="full_time",
                status="active",
                hire_date=today - timedelta(days=340),
                salary=155000.0,
                location="Remote",
            ),
            Employee(
                employee_code="EMP-005",
                first_name="Priya",
                last_name="Nair",
                email="priya.nair@hrcopilot.dev",
                title="Staff AI Engineer",
                department_id=dept_by_code["ENG"],
                employment_type="full_time",
                status="active",
                hire_date=today - timedelta(days=480),
                salary=182000.0,
                location="San Francisco, CA",
            ),
            Employee(
                employee_code="EMP-006",
                first_name="Marcus",
                last_name="Chen",
                email="marcus.chen@hrcopilot.dev",
                title="Product Designer",
                department_id=dept_by_code["PROD"],
                employment_type="full_time",
                status="on_leave",
                hire_date=today - timedelta(days=530),
                salary=138000.0,
                location="Austin, TX",
            ),
            Employee(
                employee_code="EMP-007",
                first_name="Sofia",
                last_name="Alvarez",
                email="sofia.alvarez@hrcopilot.dev",
                title="Enterprise Account Executive",
                department_id=dept_by_code["GTM"],
                employment_type="full_time",
                status="active",
                hire_date=today - timedelta(days=210),
                salary=145000.0,
                location="Chicago, IL",
            ),
            Employee(
                employee_code="EMP-008",
                first_name="Liam",
                last_name="O'Connor",
                email="liam.oconnor@hrcopilot.dev",
                title="Junior Frontend Engineer",
                department_id=dept_by_code["ENG"],
                employment_type="full_time",
                status="active",
                hire_date=today - timedelta(days=12),
                salary=112000.0,
                location="Remote",
            ),
        ]
        db.add_all(employees)
        db.flush()

        # 4. Leave Balances
        year = today.year
        for emp in employees:
            db.add_all(
                [
                    LeaveBalance(employee_id=emp.id, leave_type="annual", year=year, total_days=20.0, used_days=3.0 if emp.id == employees[3].id else 1.0),
                    LeaveBalance(employee_id=emp.id, leave_type="sick", year=year, total_days=10.0, used_days=1.0 if emp.id == employees[3].id else 0.0),
                    LeaveBalance(employee_id=emp.id, leave_type="parental", year=year, total_days=30.0, used_days=0.0),
                ]
            )

        # 5. Leave Requests
        db.add_all(
            [
                LeaveRequest(
                    employee_id=employees[3].id,
                    leave_type="annual",
                    start_date=today - timedelta(days=45),
                    end_date=today - timedelta(days=43),
                    days_count=3.0,
                    reason="Family road trip",
                    status="approved",
                    reviewed_by=users[2].id,
                    reviewer_comment="Approved! Enjoy your break.",
                    reviewed_at=datetime.now(timezone.utc) - timedelta(days=50),
                ),
                LeaveRequest(
                    employee_id=employees[3].id,
                    leave_type="annual",
                    start_date=today + timedelta(days=14),
                    end_date=today + timedelta(days=16),
                    days_count=3.0,
                    reason="Winter holiday travel",
                    status="pending",
                ),
                LeaveRequest(
                    employee_id=employees[5].id,
                    leave_type="parental",
                    start_date=today - timedelta(days=5),
                    end_date=today + timedelta(days=15),
                    days_count=15.0,
                    reason="Parental bonding leave",
                    status="approved",
                    reviewed_by=users[1].id,
                    reviewer_comment="Congratulations!",
                    reviewed_at=datetime.now(timezone.utc) - timedelta(days=10),
                ),
            ]
        )

        # 6. HR Policies
        policies = [
            HRPolicy(
                title="Annual Leave & PTO Policy",
                slug="annual-leave-pto-policy",
                category="Time Off",
                summary="Full-time employees receive 20 annual PTO days and 10 paid sick days each calendar year.",
                content=(
                    "Full-time employees accrue 20 days of Paid Time Off (PTO) per calendar year plus 10 paid sick days. "
                    "Up to 5 unused annual PTO days may roll over into the following year through March 31. "
                    "Requests of 3 or more consecutive days should be submitted at least 2 weeks in advance for manager approval."
                ),
                version="2.1",
                updated_by="hr@hrcopilot.dev",
            ),
            HRPolicy(
                title="Hybrid & Remote Work Policy",
                slug="hybrid-remote-work-policy",
                category="Workplace",
                summary="Eligible employees may work remotely up to 3 days per week or full-remote with VP approval.",
                content=(
                    "HR-Copilot operates a hybrid-first workplace. Hub employees collaborate in-office Tuesday and Wednesday "
                    "and may work remotely Monday, Thursday, and Friday. Remote employees receive a $1,000 one-time home-office "
                    "ergonomics stipend and $75/month internet reimbursement."
                ),
                version="1.4",
                updated_by="hr@hrcopilot.dev",
            ),
            HRPolicy(
                title="Parental & Family Leave Policy",
                slug="parental-family-leave-policy",
                category="Benefits",
                summary="Up to 16 weeks of 100% paid parental leave for birth, adoption, or foster placement.",
                content=(
                    "All full-time employees with at least 90 days of tenure are eligible for 16 weeks of 100% paid parental leave "
                    "within 12 months of a child's birth, adoption, or foster placement. Leave may be taken continuously or in two blocks."
                ),
                version="3.0",
                updated_by="hr@hrcopilot.dev",
            ),
            HRPolicy(
                title="Travel & Expense Reimbursement Policy",
                slug="travel-expense-reimbursement-policy",
                category="Finance",
                summary="Guidelines for business travel, meals ($75/day cap), and receipt submission within 30 days.",
                content=(
                    "Approved business travel expenses including economy airfare, standard hotel rooms, and up to $75/day for meals "
                    "are reimbursed via payroll within 10 business days. Receipts are required for any expense over $25."
                ),
                version="1.2",
                updated_by="admin@hrcopilot.dev",
            ),
            HRPolicy(
                title="Learning & Development Stipend",
                slug="learning-development-stipend",
                category="Growth",
                summary="$1,500 annual L&D budget for courses, certifications, books, and conferences.",
                content=(
                    "Every full-time employee receives a $1,500 annual Learning & Development stipend to spend on technical "
                    "certifications, online courses, books, and industry conferences with manager sign-off."
                ),
                version="1.1",
                updated_by="hr@hrcopilot.dev",
            ),
        ]
        db.add_all(policies)

        # 7. Onboarding Tasks for newest hire (Liam O'Connor)
        new_hire = employees[7]
        db.add_all(
            [
                OnboardingTask(
                    employee_id=new_hire.id,
                    title="Complete I-9 & Tax Withholding Forms",
                    category="compliance",
                    status="completed",
                    assigned_to="HR Operations",
                    due_date=today - timedelta(days=5),
                    completed_at=datetime.now(timezone.utc) - timedelta(days=6),
                ),
                OnboardingTask(
                    employee_id=new_hire.id,
                    title="Provision Laptop, SSO & GitHub Access",
                    category="it_setup",
                    status="completed",
                    assigned_to="IT Support",
                    due_date=today - timedelta(days=4),
                    completed_at=datetime.now(timezone.utc) - timedelta(days=4),
                ),
                OnboardingTask(
                    employee_id=new_hire.id,
                    title="Complete Security & Code of Conduct Training",
                    category="training",
                    status="in_progress",
                    assigned_to="Security Team",
                    due_date=today + timedelta(days=2),
                ),
                OnboardingTask(
                    employee_id=new_hire.id,
                    title="Enroll in Health, Dental & 401(k) Benefits",
                    category="benefits",
                    status="pending",
                    assigned_to="People Ops",
                    due_date=today + timedelta(days=10),
                ),
            ]
        )

        db.commit()
        print("Seeded HR-Copilot database successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
