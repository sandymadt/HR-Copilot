"""Phase 3 + Phase 5 integration tests for Employee module with RBAC."""

from uuid import uuid4

from app.models.department import Department
from app.models.user import User
from app.security.jwt import create_access_token
from app.security.password import hash_password


async def _setup_depts_and_hr_headers(db_session):
    dept = Department(name="Engineering", description="Engineering dept")
    sales = Department(name="Sales", description="Sales dept")
    hr_user = User(
        email="hrm@acme.dev",
        hashed_password=hash_password("Secret123!"),
        role="HR_MANAGER",
    )
    db_session.add_all([dept, sales, hr_user])
    await db_session.commit()
    await db_session.refresh(dept)
    token = create_access_token(str(hr_user.id), hr_user.role)
    return dept, {"Authorization": f"Bearer {token}"}


async def test_employee_lifecycle_and_business_rules(async_client, db_session) -> None:
    dept, headers = await _setup_depts_and_hr_headers(db_session)

    # 1. Create valid employee
    create_resp = await async_client.post(
        "/api/employees",
        headers=headers,
        json={
            "emp_id": "EMP001",
            "full_name": "Alex Rivera",
            "email": "alex@acme.dev",
            "department_id": str(dept.id),
            "designation": "Senior Engineer",
            "joining_date": "2024-05-01",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["emp_id"] == "EMP001"
    assert created["status"] == "ACTIVE"

    # 2. Duplicate emp_id -> 409
    dup_resp = await async_client.post(
        "/api/employees",
        headers=headers,
        json={
            "emp_id": "EMP001",
            "full_name": "Duplicate",
            "email": "dup@acme.dev",
            "department_id": str(dept.id),
            "designation": "Engineer",
            "joining_date": "2025-01-01",
        },
    )
    assert dup_resp.status_code == 409
    assert "error" in dup_resp.json()

    # 3. Bad department -> 422
    bad_dept_resp = await async_client.post(
        "/api/employees",
        headers=headers,
        json={
            "emp_id": "EMP002",
            "full_name": "Bad Dept",
            "email": "bad@acme.dev",
            "department_id": str(uuid4()),
            "designation": "Engineer",
            "joining_date": "2025-01-01",
        },
    )
    assert bad_dept_resp.status_code == 422

    # 4. Get missing employee -> 404
    missing_resp = await async_client.get("/api/employees/EMP999", headers=headers)
    assert missing_resp.status_code == 404

    # 5. Update employee
    update_resp = await async_client.put(
        "/api/employees/EMP001",
        headers=headers,
        json={"designation": "Staff Engineer"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["designation"] == "Staff Engineer"

    # 6. Filtered list
    list_resp = await async_client.get(
        "/api/employees?department=Engineering&status=ACTIVE", headers=headers
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # 7. Count endpoint
    count_resp = await async_client.get(
        "/api/employees/count?department=Engineering", headers=headers
    )
    assert count_resp.status_code == 200
    assert count_resp.json()["count"] == 1

    # 8. Soft delete -> TERMINATED
    del_resp = await async_client.delete("/api/employees/EMP001", headers=headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] == "TERMINATED"

    # Count excludes TERMINATED
    count_after = await async_client.get(
        "/api/employees/count?department=Engineering", headers=headers
    )
    assert count_after.json()["count"] == 0
