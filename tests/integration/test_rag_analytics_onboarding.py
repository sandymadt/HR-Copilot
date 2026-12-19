"""Phase 8 integration tests for RAG Policy upload/search, Analytics, and Onboarding."""

import sys
from pathlib import Path

from app.models.user import User
from app.security.jwt import create_access_token
from app.security.password import hash_password

DATABASE_DIR = Path(__file__).resolve().parents[2] / "database"
if str(DATABASE_DIR) not in sys.path:
    sys.path.insert(0, str(DATABASE_DIR))

from seed import seed_session  # noqa: E402


async def test_analytics_against_seeded_data(async_client, db_session) -> None:
    await seed_session(db_session)
    hr_exec = User(
        email="exec.check@acme.dev",
        hashed_password=hash_password("Secret123!"),
        role="HR_EXECUTIVE",
    )
    db_session.add(hr_exec)
    await db_session.commit()
    headers = {"Authorization": f"Bearer {create_access_token(str(hr_exec.id), hr_exec.role)}"}

    overview = await async_client.get("/api/analytics/overview", headers=headers)
    assert overview.status_code == 200
    body = overview.json()
    assert body["total_employees"] == 24
    assert body["department_count"] == 6
    assert body["on_leave_employees"] == 2
    assert body["pending_leave_approvals"] == 1

    depts = await async_client.get("/api/analytics/departments", headers=headers)
    assert depts.status_code == 200
    assert len(depts.json()) == 6

    trends = await async_client.get("/api/analytics/joining-trends", headers=headers)
    assert trends.status_code == 200
    assert len(trends.json()) >= 1


async def test_onboarding_checklist_and_completion_pct(async_client, db_session) -> None:
    await seed_session(db_session)
    hr_exec = User(
        email="onboard.hr@acme.dev",
        hashed_password=hash_password("Secret123!"),
        role="HR_EXECUTIVE",
    )
    db_session.add(hr_exec)
    await db_session.commit()
    headers = {"Authorization": f"Bearer {create_access_token(str(hr_exec.id), hr_exec.role)}"}

    # EMP024 has 4 seeded tasks, 2 completed => 50.0%
    checklist = await async_client.get("/api/onboarding/EMP024", headers=headers)
    assert checklist.status_code == 200
    assert checklist.json()["total"] == 4
    assert checklist.json()["completed"] == 2
    assert checklist.json()["completion_pct"] == 50.0

    # Add 1 custom task -> 5 total, 2/5 = 40.0%
    add_resp = await async_client.post(
        "/api/onboarding/EMP024/tasks",
        headers=headers,
        json={"task_name": "Meet engineering buddy", "category": "TRAINING"},
    )
    assert add_resp.status_code == 201
    new_task_id = add_resp.json()[0]["id"]

    # Complete the new task -> 3/5 = 60.0%
    comp_resp = await async_client.post(
        f"/api/onboarding/tasks/{new_task_id}/complete",
        headers=headers,
    )
    assert comp_resp.status_code == 200
    assert comp_resp.json()["completed"] is True

    after = await async_client.get("/api/onboarding/EMP024", headers=headers)
    assert after.json()["completion_pct"] == 60.0


async def test_policy_upload_rag_citations_and_empty_kb(async_client, db_session) -> None:
    hr_mgr = User(
        email="pol.mgr@acme.dev",
        hashed_password=hash_password("Secret123!"),
        role="HR_MANAGER",
    )
    emp_user = User(
        email="pol.emp@acme.dev",
        hashed_password=hash_password("Secret123!"),
        role="EMPLOYEE",
    )
    db_session.add_all([hr_mgr, emp_user])
    await db_session.commit()

    hr_headers = {"Authorization": f"Bearer {create_access_token(str(hr_mgr.id), hr_mgr.role)}"}
    emp_headers = {"Authorization": f"Bearer {create_access_token(str(emp_user.id), emp_user.role)}"}

    # Empty KB -> explicit unavailable answer
    empty_ask = await async_client.post(
        "/api/ai/ask-policy",
        headers=emp_headers,
        json={"question": "How many days of casual leave do employees receive?"},
    )
    assert empty_ask.status_code == 200
    assert empty_ask.json()["in_knowledge_base"] is False
    assert empty_ask.json()["sources"] == []

    # EMPLOYEE cannot upload policy -> 403
    forbidden_upload = await async_client.post(
        "/api/policies/upload",
        headers=emp_headers,
        data={"title": "Blocked", "category": "General"},
        files={"file": ("policy.txt", b"Blocked content", "text/plain")},
    )
    assert forbidden_upload.status_code == 403

    # HR_MANAGER uploads policy -> 201
    policy_text = (
        b"Company Leave Policy: Employees receive 12 casual leave days, 8 sick leave days, "
        b"and 15 earned leave days annually. Up to 5 unused earned days carry over."
    )
    upload_resp = await async_client.post(
        "/api/policies/upload",
        headers=hr_headers,
        data={"title": "Annual Leave Policy", "category": "Leave"},
        files={"file": ("leave_policy.txt", policy_text, "text/plain")},
    )
    assert upload_resp.status_code == 201

    list_resp = await async_client.get("/api/policies", headers=emp_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Cited RAG answer
    ask_resp = await async_client.post(
        "/api/ai/ask-policy",
        headers=emp_headers,
        json={"question": "casual leave days and carryover"},
    )
    assert ask_resp.status_code == 200
    assert ask_resp.json()["in_knowledge_base"] is True
    assert ask_resp.json()["sources"][0]["title"] == "Annual Leave Policy"
