"""JWT token creation and decoding utilities.

Mentor note:
Every refresh token carries a unique `jti` (JWT ID) stored in Redis. Rotating
the `jti` on every `/auth/refresh` guarantees single-use refresh tokens.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import uuid4

import jwt

from app.config import get_settings
from app.utils.exceptions import UnauthorizedActionError


def create_access_token(
    subject: str,
    role: str,
    extra_claims: Optional[dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    delta = expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + delta,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(
    subject: str,
    role: str,
    jti: Optional[str] = None,
    expires_delta: Optional[timedelta] = None,
) -> tuple[str, str]:
    """Create a signed JWT refresh token and return (token, jti)."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    token_jti = jti or str(uuid4())
    delta = expires_delta or timedelta(days=settings.refresh_token_expire_days)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "refresh",
        "jti": token_jti,
        "iat": now,
        "exp": now + delta,
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, token_jti


def decode_token(token: str, expected_type: Optional[str] = None) -> dict[str, Any]:
    """Decode and validate a JWT token, raising UnauthorizedActionError on failure."""
    settings = get_settings()
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError as exc:
        raise UnauthorizedActionError(
            "Invalid or expired authentication token.",
            status_code=401,
        ) from exc

    if expected_type and payload.get("type") != expected_type:
        raise UnauthorizedActionError(
            f"Invalid token type; expected '{expected_type}'.",
            status_code=401,
        )
    if not payload.get("sub"):
        raise UnauthorizedActionError("Token missing subject claim.", status_code=401)
    return payload
