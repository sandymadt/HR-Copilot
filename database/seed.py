"""Idempotent async database seed script (6 departments, 24 employees, users, leaves)."""

import asyncio
import sys
from datetime import date, timedelta
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

import app.models  # noqa: E402, F401
from app.database import SessionLocal, init_db  # noqa: E402
from app.models.department import Department  # noqa: E402
from app.models.employee import Employee  # noqa: E402
from app.models.leave import LeaveBalance, LeaveRequest, LeaveTransaction  # noqa: E402
from app.models.onboarding import OnboardingTask  # noqa: E402
from app.models.user import User  # noqa: E402
from app.security.password import hash_password  # noqa: E402

DEPARTMENTS = [
    ("Engineering", "Core product, platform, and AI engineering"),
    ("Human Resources", "People operations, talent, and culture"),
    ("Product", "Product management and UX design"),
    ("Sales", "Enterprise sales and customer growth"),
    ("Finance", "Accounting, FP&A, and compliance"),
    ("Operations", "IT, workplace, and business operations"),
]

SAMPLE_EMPLOYEES = [
    ("EMP001", "Maya Lin", "admin@hrcopilot.dev", "Operations", "VP of Operations", 1900, "ACTIVE"),
    ("EMP002", "Jordan Patel", "hr.manager@hrcopilot.dev", "Human Resources", "HR Manager", 1600, "ACTIVE"),
    ("EMP003", "Elena Rostova", "hr.exec@hrcopilot.dev", "Human Resources", "HR Executive", 900, "ACTIVE"),
    ("EMP004", "Alex Rivera", "alex.rivera@hrcopilot.dev", "Engineering", "Senior Backend Engineer", 1200, "ACTIVE"),
    ("EMP005", "Priya Nair", "priya.nair@hrcopilot.dev", "Engineering", "Staff AI Engineer", 2100, "ACTIVE"),
    ("EMP006", "Liam O'Connor", "liam.oconnor@hrcopilot.dev", "Engineering", "Frontend Engineer", 25, "ACTIVE"),
    ("EMP007", "Marcus Chen", "marcus.chen@hrcopilot.dev", "Product", "Lead Product Designer", 1400, "ON_LEAVE"),
    ("EMP008", "Sofia Alvarez", "sofia.alvarez@hrcopilot.dev", "Sales", "Enterprise Account Executive", 800, "ACTIVE"),
    ("EMP009", "Noah Brooks", "noah.brooks@hrcopilot.dev", "Engineering", "DevOps Architect", 1950, "ACTIVE"),
    ("EMP010", "Hannah Kim", "hannah.kim@hrcopilot.dev", "Product", "Senior Product Manager", 1100, "ACTIVE"),
    ("EMP011", "Daniel Foster", "daniel.foster@hrcopilot.dev", "Finance", "Controller", 1850, "ACTIVE"),
    ("EMP012", "Aisha Khan", "aisha.khan@hrcopilot.dev", "Engineering", "ML Systems Engineer", 650, "ACTIVE"),
    ("EMP013", "Lucas Weber", "lucas.weber@hrcopilot.dev", "Sales", "Solutions Engineer", 540, "ACTIVE"),
    ("EMP014", "Chloe Martin", "chloe.martin@hrcopilot.dev", "Human Resources", "Technical Recruiter", 420, "ACTIVE"),
    ("EMP015", "Ethan Wright", "ethan.wright@hrcopilot.dev", "Engineering", "Platform Engineer", 2020, "ACTIVE"),
    ("EMP016", "Zoe Campbell", "zoe.campbell@hrcopilot.dev", "Operations", "IT Security Specialist", 730, "ACTIVE"),
    ("EMP017", "Omar Hassan", "omar.hassan@hrcopilot.dev", "Finance", "FP&A Analyst", 310, "ACTIVE"),
    ("EMP018", "Grace Liu", "grace.liu@hrcopilot.dev", "Engineering", "QA Automation Lead", 1500, "ACTIVE"),
    ("EMP019", "Mateo Silva", "mateo.silva@hrcopilot.dev", "Sales", "Account Manager", 280, "ON_LEAVE"),
    ("EMP020", "Natalie Scott", "natalie.scott@hrcopilot.dev", "Product", "UX Researcher", 190, "ACTIVE"),
    ("EMP021", "Ryan Murphy", "ryan.murphy@hrcopilot.dev", "Engineering", "Cloud Engineer", 980, "ACTIVE"),
    ("EMP022", "Sana Verma", "sana.verma@hrcopilot.dev", "Engineering", "Data Engineer", 120, "ACTIVE"),
    ("EMP023", "Victor Hugo", "victor.hugo@hrcopilot.dev", "Operations", "Workplace Coordinator", 60, "ACTIVE"),
    ("EMP024", "Clara Bennett", "clara.bennett@hrcopilot.dev", "Engineering", "Junior Software Engineer", 10, "ACTIVE"),
]


async def seed_session(db: AsyncSession) -> bool:
    """Populate database idempotently. Returns True if seeded, False if skipped."""
    existing = await db.scalar(select(User.id).limit(1))
    if existing is not None:
        return False

    today = date.today()

    # 1. Users
    admin_user = User(
        email="admin@hrcopilot.dev",
        hashed_password=hash_password("Admin@123"),
        role="ADMIN",
    )
    hr_mgr_user = User(
        email="hr.manager@hrcopilot.dev",
        hashed_password=hash_password("HrManager@123"),
        role="HR_MANAGER",
    )
    hr_exec_user = User(
        email="hr.exec@hrcopilot.dev",
        hashed_password=hash_password("HrExec@123"),
        role="HR_EXECUTIVE",
    )
    emp_user = User(
        email="alex.rivera@hrcopilot.dev",
        hashed_password=hash_password("Employee@123"),
        role="EMPLOYEE",
    )
    db.add_all([admin_user, hr_mgr_user, hr_exec_user, emp_user])
    await db.flush()

    user_by_email = {
        "admin@hrcopilot.dev": admin_user.id,
        "hr.manager@hrcopilot.dev": hr_mgr_user.id,
        "hr.exec@hrcopilot.dev": hr_exec_user.id,
        "alex.rivera@hrcopilot.dev": emp_user.id,
    }

    # 2. Departments
    dept_map: dict[str, Department] = {}
    for name, desc in DEPARTMENTS:
        dept = Department(name=name, description=desc)
        db.add(dept)
        dept_map[name] = dept
    await db.flush()

    # 3. Employees + Leave Balances
    emp_map: dict[str, Employee] = {}
    for idx, (emp_id, full_name, email, dept_name, title, tenure_days, status) in enumerate(
        SAMPLE_EMPLOYEES
    ):
        emp = Employee(
            emp_id=emp_id,
            user_id=user_by_email.get(email),
            full_name=full_name,
            email=email,
            department_id=dept_map[dept_name].id,
            designation=title,
            joining_date=today - timedelta(days=tenure_days),
            manager_id=emp_map["EMP001"].id if idx > 0 else None,
            status=status,
        )
        db.add(emp)
        await db.flush()
        emp_map[emp_id] = emp

        db.add(
            LeaveBalance(
                employee_id=emp.id,
                casual_total=12,
                casual_used=2 if emp_id == "EMP004" else 0,
                sick_total=8,
                sick_used=1 if emp_id == "EMP004" else 0,
                earned_total=15,
                earned_used=3 if emp_id == "EMP007" else 0,
                year=today.year,
            )
        )

    # 4. Sample Leave Requests + Immutable Transactions
    leave_1 = LeaveRequest(
        employee_id=emp_map["EMP004"].id,
        leave_type="CASUAL",
        start_date=today + timedelta(days=10),
        end_date=today + timedelta(days=12),
        days=3,
        status="PENDING",
        reason="Family trip",
    )
    leave_2 = LeaveRequest(
        employee_id=emp_map["EMP007"].id,
        leave_type="EARNED",
        start_date=today - timedelta(days=1),
        end_date=today + timedelta(days=1),
        days=3,
        status="APPROVED",
        reason="Annual vacation",
        approved_by=emp_map["EMP002"].id,
    )
    db.add_all([leave_1, leave_2])
    await db.flush()

    db.add_all(
        [
            LeaveTransaction(
                leave_request_id=leave_1.id,
                old_status=None,
                new_status="PENDING",
                actor_id=emp_map["EMP004"].id,
                note="Submitted leave application",
            ),
            LeaveTransaction(
                leave_request_id=leave_2.id,
                old_status="PENDING",
                new_status="APPROVED",
                actor_id=emp_map["EMP002"].id,
                note="Approved by HR Manager",
            ),
        ]
    )

    # 5. Onboarding Tasks for recent hire EMP024
    new_hire = emp_map["EMP024"]
    db.add_all(
        [
            OnboardingTask(
                employee_id=new_hire.id,
                task_name="Submit signed I-9 & tax documents",
                category="DOCUMENTS",
                due_date=today + timedelta(days=2),
                completed=True,
            ),
            OnboardingTask(
                employee_id=new_hire.id,
                task_name="Configure MacBook Pro and VPN access",
                category="EQUIPMENT",
                due_date=today + timedelta(days=3),
                completed=True,
            ),
            OnboardingTask(
                employee_id=new_hire.id,
                task_name="Provision GitHub & SSO permissions",
                category="ACCESS",
                due_date=today + timedelta(days=4),
                completed=False,
            ),
            OnboardingTask(
                employee_id=new_hire.id,
                task_name="Complete Security & Compliance Training",
                category="TRAINING",
                due_date=today + timedelta(days=7),
                completed=False,
            ),
        ]
    )

    await db.commit()
    return True


async def main() -> None:
    await init_db()
    async with SessionLocal() as session:
        seeded = await seed_session(session)
        print("Database seeded with 6 departments and 24 employees." if seeded else "Already seeded.")


if __name__ == "__main__":
    asyncio.run(main())
