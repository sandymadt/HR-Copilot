"""Phase 1 unit tests: config defaults, JWT lifecycle, exceptions, and /api/health."""

from datetime import timedelta

import pytest

from app.config import Settings, get_settings
from app.security.jwt import create_access_token, create_refresh_token, decode_token
from app.utils.exceptions import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    UnauthorizedActionError,
)


def test_settings_defaults() -> None:
    settings = get_settings()
    assert settings.api_prefix == "/api"
    assert settings.llm_provider in {"openai", "anthropic"}
    assert settings.access_token_expire_minutes > 0


def test_settings_rejects_weak_secret_in_prod() -> None:
    with pytest.raises(ValueError, match="Unsafe JWT_SECRET_KEY"):
        Settings(debug=False, jwt_secret_key="change-me")


def test_jwt_roundtrip_extra_claims_and_expiry() -> None:
    token = create_access_token(
        subject="user-123",
        role="HR_MANAGER",
        extra_claims={"email": "hr@acme.dev"},
    )
    decoded = decode_token(token, expected_type="access")
    assert decoded["sub"] == "user-123"
    assert decoded["role"] == "HR_MANAGER"
    assert decoded["email"] == "hr@acme.dev"

    refresh_tok, jti = create_refresh_token(subject="user-123", role="HR_MANAGER")
    decoded_refresh = decode_token(refresh_tok, expected_type="refresh")
    assert decoded_refresh["jti"] == jti

    expired = create_access_token(
        subject="user-123",
        role="EMPLOYEE",
        expires_delta=timedelta(seconds=-5),
    )
    with pytest.raises(UnauthorizedActionError):
        decode_token(expired, expected_type="access")


def test_domain_exception_status_codes() -> None:
    assert NotFoundError("missing").status_code == 404
    assert ConflictError("dup").status_code == 409
    assert BusinessRuleError("bad rule").status_code == 422
    assert UnauthorizedActionError("denied").status_code == 403


async def test_health_endpoint(async_client) -> None:
    resp = await async_client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
