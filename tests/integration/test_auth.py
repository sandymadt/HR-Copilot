"""Phase 5 integration tests: Auth lifecycle, refresh-token rotation, and table-driven 403 RBAC."""

from datetime import date
from uuid import uuid4

import pytest

from app.models.department import Department
from app.models.employee import Employee
from app.models.user import User
from app.security.jwt import create_access_token
from app.security.password import hash_password


async def test_auth_register_login_refresh_rotation_and_logout(async_client) -> None:
    # 1. Register -> 201 + TokenPair
    reg_resp = await async_client.post(
        "/api/auth/register",
        json={"email": "alice@acme.dev", "password": "Password123!", "role": "EMPLOYEE"},
    )
    assert reg_resp.status_code == 201
    pair1 = reg_resp.json()
    assert pair1["access_token"]
    assert pair1["refresh_token"]

    # 2. Duplicate register -> 409
    dup_resp = await async_client.post(
        "/api/auth/register",
        json={"email": "alice@acme.dev", "password": "Password123!", "role": "EMPLOYEE"},
    )
    assert dup_resp.status_code == 409

    # 3. Bad role -> 422
    bad_role = await async_client.post(
        "/api/auth/register",
        json={"email": "bob@acme.dev", "password": "Password123!", "role": "SUPERHERO"},
    )
    assert bad_role.status_code == 422

    # 4. Login valid
    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": "alice@acme.dev", "password": "Password123!"},
    )
    assert login_resp.status_code == 200
    rt1 = login_resp.json()["refresh_token"]

    # 5. Wrong password -> 422
    wrong_pw = await async_client.post(
        "/api/auth/login",
        json={"email": "alice@acme.dev", "password": "WrongPassword!"},
    )
    assert wrong_pw.status_code == 422

    # 6. Refresh rotation revokes old refresh token
    ref_resp = await async_client.post(f"/api/auth/refresh?refresh_token={rt1}")
    assert ref_resp.status_code == 200
    rt2 = ref_resp.json()["refresh_token"]
    assert rt2 != rt1

    replay_resp = await async_client.post(f"/api/auth/refresh?refresh_token={rt1}")
    assert replay_resp.status_code == 401

    # 7. Logout revokes active refresh token
    out_resp = await async_client.post(f"/api/auth/logout?refresh_token={rt2}")
    assert out_resp.status_code == 204
    after_logout = await async_client.post(f"/api/auth/refresh?refresh_token={rt2}")
    assert after_logout.status_code == 401


@pytest.mark.parametrize(
    "role,method,path,body",
    [
        ("EMPLOYEE", "GET", "/api/employees", None),
        ("EMPLOYEE", "GET", "/api/employees/count", None),
        ("EMPLOYEE", "GET", "/api/employees/EMP099", None),
        (
            "EMPLOYEE",
            "POST",
            "/api/employees",
            {
                "emp_id": "EMP050",
                "full_name": "X",
                "email": "x@acme.dev",
                "department_id": str(uuid4()),
                "designation": "Dev",
                "joining_date": "2026-01-01",
            },
        ),
        ("HR_EXECUTIVE", "POST", "/api/employees/departments", {"name": "Legal"}),
        ("HR_EXECUTIVE", "PUT", "/api/employees/EMP099", {"designation": "Lead"}),
        ("HR_EXECUTIVE", "DELETE", "/api/employees/EMP099", None),
        ("HR_MANAGER", "DELETE", "/api/employees/EMP099?hard=true", None),
        ("HR_EXECUTIVE", "POST", f"/api/leaves/{uuid4()}/approve", {}),
        ("HR_EXECUTIVE", "POST", f"/api/leaves/{uuid4()}/reject", {}),
        ("HR_MANAGER", "GET", "/api/auth/users", None),
        ("EMPLOYEE", "GET", "/api/leaves/balance/EMP099", None),
    ],
)
async def test_rbac_table_driven_403_paths(
    async_client, db_session, role: str, method: str, path: str, body
) -> None:
    dept = Department(name="Eng", description="Eng")
    db_session.add(dept)
    await db_session.flush()

    user = User(
        email=f"{role.lower()}@acme.dev",
        hashed_password=hash_password("Secret123!"),
        role=role,
    )
    db_session.add(user)
    await db_session.flush()

    emp = Employee(
        emp_id="EMP001",
        user_id=user.id,
        full_name="Actor User",
        email=user.email,
        department_id=dept.id,
        designation="Staff",
        joining_date=date(2025, 1, 1),
    )
    db_session.add(emp)
    await db_session.commit()

    headers = {"Authorization": f"Bearer {create_access_token(str(user.id), role)}"}
    resp = await async_client.request(method, path, headers=headers, json=body)
    assert resp.status_code == 403, f"Expected 403 for {role} {method} {path}, got {resp.status_code}"
