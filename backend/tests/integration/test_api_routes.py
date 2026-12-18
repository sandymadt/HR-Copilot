"""Integration tests for FastAPI REST endpoints."""


def test_health_endpoint(client) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_employee_crud_and_rbac(client, seeded_data) -> None:
    admin_headers = {"Authorization": f"Bearer {seeded_data['admin_token']}"}
    emp_headers = {"Authorization": f"Bearer {seeded_data['employee_token']}"}
    dept_id = seeded_data["department"].id

    # Employee cannot create another employee
    forbidden_resp = client.post(
        "/api/v1/employees",
        headers=emp_headers,
        json={
            "employee_code": "EMP-200",
            "first_name": "Jane",
            "last_name": "Doe",
            "email": "jane@test.dev",
            "title": "QA Engineer",
            "department_id": dept_id,
            "hire_date": "2026-01-10",
            "salary": 95000,
        },
    )
    assert forbidden_resp.status_code == 403

    # Admin creates employee
    create_resp = client.post(
        "/api/v1/employees",
        headers=admin_headers,
        json={
            "employee_code": "EMP-200",
            "first_name": "Jane",
            "last_name": "Doe",
            "email": "jane@test.dev",
            "title": "QA Engineer",
            "department_id": dept_id,
            "hire_date": "2026-01-10",
            "salary": 95000,
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["email"] == "jane@test.dev"

    # Search returns created employee
    list_resp = client.get("/api/v1/employees?q=Jane", headers=emp_headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1


def test_leave_apply_and_approve_flow(client, seeded_data) -> None:
    admin_headers = {"Authorization": f"Bearer {seeded_data['admin_token']}"}
    emp_headers = {"Authorization": f"Bearer {seeded_data['employee_token']}"}

    apply_resp = client.post(
        "/api/v1/leaves",
        headers=emp_headers,
        json={
            "leave_type": "annual",
            "start_date": "2026-12-21",
            "end_date": "2026-12-22",
            "reason": "Winter break",
        },
    )
    assert apply_resp.status_code == 201
    leave_id = apply_resp.json()["id"]
    assert apply_resp.json()["days_count"] == 2.0

    review_resp = client.patch(
        f"/api/v1/leaves/{leave_id}/review",
        headers=admin_headers,
        json={"status": "approved", "comment": "Approved"},
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["status"] == "approved"


def test_ai_chat_and_policy_citations(client, seeded_data) -> None:
    emp_headers = {"Authorization": f"Bearer {seeded_data['employee_token']}"}
    resp = client.post(
        "/api/v1/ai/chat",
        headers=emp_headers,
        json={"message": "What is our remote work policy?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["intent"] == "policy_qa"
    assert "Remote Work Policy" in body["citations"]
