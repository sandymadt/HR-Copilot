"""FastAPI dependencies for JWT authentication, hierarchical RBAC, and Redis rate limiting."""

from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.redis_client import get_redis
from app.security.jwt import decode_token
from app.security.rbac import enforce_min_role
from app.utils.exceptions import AppException, UnauthorizedActionError

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Decode Bearer access token and load active User from database."""
    if not credentials or not credentials.credentials:
        raise UnauthorizedActionError("Authentication token is required.", status_code=401)

    payload = decode_token(credentials.credentials, expected_type="access")
    try:
        user_uuid = UUID(payload["sub"])
    except ValueError as exc:
        raise UnauthorizedActionError("Invalid subject UUID in token.", status_code=401) from exc

    user = await db.get(User, user_uuid)
    if not user or not user.is_active:
        raise UnauthorizedActionError("User account is inactive or missing.", status_code=401)
    return user


def RoleGuard(min_role: str) -> Callable[..., Awaitable[User]]:
    """Dependency factory requiring `min_role` or higher in ROLE_RANK."""

    async def _guard(current_user: User = Depends(get_current_user)) -> User:
        enforce_min_role(current_user, min_role)
        return current_user

    return _guard


def RateLimiter(scope: str, limit_getter: Callable[[], int]) -> Callable[..., Any]:
    """Sliding-window Redis counter rate limiter per client IP and scope."""

    async def _limit(request: Request, redis: Any = Depends(get_redis)) -> None:
        client_ip = request.client.host if request.client else "unknown"
        key = f"ratelimit:{scope}:{client_ip}"
        max_requests = limit_getter()
        count = int(await redis.incr(key))
        if count == 1:
            await redis.expire(key, 60)
        if count > max_requests:
            raise AppException(
                f"Rate limit exceeded for {scope}. Max {max_requests} requests/minute.",
                status_code=429,
            )

    return _limit


auth_rate_limit = RateLimiter("auth", lambda: get_settings().rate_limit_auth_per_minute)
ai_rate_limit = RateLimiter("ai", lambda: get_settings().rate_limit_ai_per_minute)
