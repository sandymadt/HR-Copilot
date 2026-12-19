"""Phase 10 security hardening tests: rate limiting, secret check, CORS, and audit logs."""

import pytest

from app.config import Settings, get_settings
from app.main import create_app
from app.models.user import User
from app.security.jwt import create_access_token
from app.security.password import hash_password


def test_production_secret_validation_refuses_placeholder(monkeypatch) -> None:
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="Unsafe JWT_SECRET_KEY"):
        Settings(debug=False, jwt_secret_key="dev-only-insecure-secret-replace-before-production")

    prod_settings = Settings(
        debug=False,
        jwt_secret_key="a-very-strong-production-secret-key-with-length-32",
    )
    assert prod_settings.debug is False
    get_settings.cache_clear()


def test_cors_locked_to_configured_origins() -> None:
    app = create_app()
    cors_mw = [m for m in app.user_middleware if "CORSMiddleware" in str(m.cls)]
    assert len(cors_mw) == 1
    assert "*" not in cors_mw[0].kwargs["allow_origins"]


async def test_auth_and_ai_rate_limiting_returns_429(
    async_client, db_session, monkeypatch
) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MINUTE", "2")
    monkeypatch.setenv("RATE_LIMIT_AI_PER_MINUTE", "2")
    get_settings.cache_clear()

    try:
        # 2 auth attempts allowed, 3rd returns 429
        for _ in range(2):
            r = await async_client.post(
                "/api/auth/login",
                json={"email": "nobody@acme.dev", "password": "wrong"},
            )
            assert r.status_code == 422

        r3 = await async_client.post(
            "/api/auth/login",
            json={"email": "nobody@acme.dev", "password": "wrong"},
        )
        assert r3.status_code == 429
        assert "rate limit" in r3.json()["error"].lower()

        # AI rate limit check
        user = User(
            email="rate@acme.dev",
            hashed_password=hash_password("Secret123!"),
            role="EMPLOYEE",
        )
        db_session.add(user)
        await db_session.commit()
        headers = {"Authorization": f"Bearer {create_access_token(str(user.id), user.role)}"}

        for _ in range(2):
            ai_r = await async_client.post(
                "/api/ai/ask-policy",
                headers=headers,
                json={"question": "leave policy"},
            )
            assert ai_r.status_code == 200

        ai_r3 = await async_client.post(
            "/api/ai/ask-policy",
            headers=headers,
            json={"question": "leave policy"},
        )
        assert ai_r3.status_code == 429
    finally:
        get_settings.cache_clear()
