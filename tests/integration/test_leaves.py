"""Phase 4 + Phase 5 integration tests for Leave Management with RBAC."""

from datetime import date

from sqlalchemy import select

from app.models.audit_log import AuditLog
from app.models.department import Department
from app.models.employee import Employee
from app.models.leave import LeaveBalance, LeaveTransaction
from app.models.user import User
from app.security.jwt import create_access_token
from app.security.password import hash_password


async def _seed_leave_actors(db_session):
    dept = Department(name="Engineering", description="Eng")
    db_session.add(dept)
    await db_session.flush()

    hr_user = User(
        email="hrm@acme.dev",
        hashed_password=hash_password("Secret123!"),
        role="HR_MANAGER",
    )
    emp_user = User(
        email="emp@acme.dev",
        hashed_password=hash_password("Secret123!"),
        role="EMPLOYEE",
    )
    db_session.add_all([hr_user, emp_user])
    await db_session.flush()

    hr_emp = Employee(
        emp_id="EMP002",
        user_id=hr_user.id,
        full_name="Jordan HR",
        email="hrm@acme.dev",
        department_id=dept.id,
        designation="HR Manager",
        joining_date=date(2022, 1, 1),
    )
    worker = Employee(
        emp_id="EMP001",
        user_id=emp_user.id,
        full_name="Alex Worker",
        email="emp@acme.dev",
        department_id=dept.id,
        designation="Engineer",
        joining_date=date(2024, 1, 1),
    )
    other = Employee(
        emp_id="EMP003",
        full_name="Other Worker",
        email="other@acme.dev",
        department_id=dept.id,
        designation="Engineer",
        joining_date=date(2024, 2, 1),
    )
    db_session.add_all([hr_emp, worker, other])
    await db_session.flush()

    db_session.add_all(
        [
            LeaveBalance(employee_id=worker.id),
            LeaveBalance(employee_id=other.id),
        ]
    )
    await db_session.commit()

    return (
        {"Authorization": f"Bearer {create_access_token(str(emp_user.id), emp_user.role)}"},
        {"Authorization": f"Bearer {create_access_token(str(hr_user.id), hr_user.role)}"},
    )


async def test_leave_rules_overlap_balance_approve_reject_cancel(async_client, db_session) -> None:
    emp_headers, hr_headers = await _seed_leave_actors(db_session)

    # 1. Valid apply (3 days CASUAL)
    apply_resp = await async_client.post(
        "/api/leaves",
        headers=emp_headers,
        json={
            "employee_id": "EMP001",
            "leave_type": "CASUAL",
            "start_date": "2026-06-01",
            "end_date": "2026-06-03",
            "reason": "Summer break",
        },
    )
    assert apply_resp.status_code == 201
    leave_1_id = apply_resp.json()["id"]
    assert apply_resp.json()["days"] == 3
    assert apply_resp.json()["status"] == "PENDING"

    # 2. Overlapping same-type request -> 422
    overlap_resp = await async_client.post(
        "/api/leaves",
        headers=emp_headers,
        json={
            "employee_id": "EMP001",
            "leave_type": "CASUAL",
            "start_date": "2026-06-02",
            "end_date": "2026-06-04",
        },
    )
    assert overlap_resp.status_code == 422

    # 3. Insufficient balance (>8 SICK days) -> 422
    excess_resp = await async_client.post(
        "/api/leaves",
        headers=emp_headers,
        json={
            "employee_id": "EMP001",
            "leave_type": "SICK",
            "start_date": "2026-07-01",
            "end_date": "2026-07-12",
        },
    )
    assert excess_resp.status_code == 422

    # 4. Balance read
    bal_resp = await async_client.get("/api/leaves/balance/EMP001", headers=emp_headers)
    assert bal_resp.status_code == 200
    assert bal_resp.json()["casual_remaining"] == 12

    # 5. Approve by EMPLOYEE role -> 403
    forbidden_approve = await async_client.post(
        f"/api/leaves/{leave_1_id}/approve",
        headers=emp_headers,
        json={"approver_id": "EMP001"},
    )
    assert forbidden_approve.status_code == 403

    # 6. Pending queue shows 1 request for HR_MANAGER
    pending_resp = await async_client.get("/api/leaves?status=PENDING", headers=hr_headers)
    assert pending_resp.status_code == 200
    assert len(pending_resp.json()) == 1

    # 7. Approve by HR_MANAGER
    approve_resp = await async_client.post(
        f"/api/leaves/{leave_1_id}/approve",
        headers=hr_headers,
        json={"approver_id": "EMP002", "note": "Enjoy!"},
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "APPROVED"

    bal_after = await async_client.get("/api/leaves/balance/EMP001", headers=emp_headers)
    assert bal_after.json()["casual_used"] == 3
    assert bal_after.json()["casual_remaining"] == 9

    # 8. Cancel already-approved leave -> 422
    cancel_approved = await async_client.post(
        f"/api/leaves/{leave_1_id}/cancel",
        headers=emp_headers,
    )
    assert cancel_approved.status_code == 422

    # 9. Apply second leave and cancel own PENDING request
    apply_2 = await async_client.post(
        "/api/leaves",
        headers=emp_headers,
        json={
            "employee_id": "EMP001",
            "leave_type": "SICK",
            "start_date": "2026-08-01",
            "end_date": "2026-08-01",
        },
    )
    leave_2_id = apply_2.json()["id"]
    cancel_own = await async_client.post(
        f"/api/leaves/{leave_2_id}/cancel",
        headers=emp_headers,
    )
    assert cancel_own.status_code == 200
    assert cancel_own.json()["status"] == "CANCELLED"

    # 10. Apply third leave (by HR on behalf of EMP003) and reject by HR_MANAGER
    apply_3 = await async_client.post(
        "/api/leaves",
        headers=hr_headers,
        json={
            "employee_id": "EMP003",
            "leave_type": "EARNED",
            "start_date": "2026-09-01",
            "end_date": "2026-09-02",
        },
    )
    leave_3_id = apply_3.json()["id"]
    reject_resp = await async_client.post(
        f"/api/leaves/{leave_3_id}/reject",
        headers=hr_headers,
        json={"approver_id": "EMP002", "note": "Team freeze"},
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "REJECTED"

    # Immutable transactions + audit log rows written
    txns = list((await db_session.scalars(select(LeaveTransaction))).all())
    assert len(txns) == 6
    audits = list((await db_session.scalars(select(AuditLog))).all())
    assert any(a.action == "leave.approve" for a in audits)
    assert any(a.action == "leave.reject" for a in audits)
