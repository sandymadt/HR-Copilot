"""Unit tests for password hashing, JWT tokens, leave calculations, and policy RAG."""

from datetime import date

import pytest

from app.schemas.ai import PolicyCreate
from app.schemas.leave import LeaveRequestCreate
from app.security.jwt import create_access_token, decode_token
from app.security.password import hash_password, verify_password
from app.services.leave_service import LeaveService, calculate_business_days
from app.services.policy_service import PolicyService
from app.utils.exceptions import AppException


def test_password_hash_and_verify() -> None:
    hashed = hash_password("SuperSecret123!")
    assert hashed != "SuperSecret123!"
    assert verify_password("SuperSecret123!", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_create_and_decode() -> None:
    token = create_access_token(user_id=42, role="hr_manager")
    payload = decode_token(token, expected_type="access")
    assert payload["sub"] == "42"
    assert payload["role"] == "hr_manager"


def test_calculate_business_days_skips_weekends() -> None:
    # Mon Dec 21 to Fri Dec 25, 2026 => 5 business days
    assert calculate_business_days(date(2026, 12, 21), date(2026, 12, 25)) == 5.0
    # Fri Dec 18 to Mon Dec 21, 2026 => 2 business days
    assert calculate_business_days(date(2026, 12, 18), date(2026, 12, 21)) == 2.0


def test_leave_request_insufficient_balance(db_session, seeded_data) -> None:
    emp = seeded_data["employee"]
    service = LeaveService(db_session)
    payload = LeaveRequestCreate(
        employee_id=emp.id,
        leave_type="annual",
        start_date=date(2026, 1, 5),
        end_date=date(2026, 2, 15),
        reason="Extended vacation",
    )
    with pytest.raises(AppException):
        service.create_request(emp.id, payload)


def test_policy_rag_search_ranks_relevant_document(db_session, seeded_data) -> None:
    service = PolicyService(db_session)
    service.create_policy(
        PolicyCreate(
            title="Travel Reimbursement",
            category="Finance",
            summary="Meal caps and receipts.",
            content="Receipts are required for business travel expenses over $25.",
        ),
        updated_by="admin@test.dev",
    )
    results = service.search_policies("remote work stipend", top_k=2)
    assert len(results) >= 1
    assert results[0].policy.title == "Remote Work Policy"
