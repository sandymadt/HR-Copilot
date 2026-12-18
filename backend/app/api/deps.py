"""FastAPI dependency injection for database, auth, and RBAC guards."""

from typing import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.security.jwt import decode_token
from app.security.rbac import enforce_roles
from app.utils.exceptions import UnauthorizedError

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT and return the active User."""
    if not credentials or not credentials.credentials:
        raise UnauthorizedError("Authentication token is required.")

    payload = decode_token(credentials.credentials, expected_type="access")
    user_id = int(payload["sub"])
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise UnauthorizedError("User account is inactive or no longer exists.")
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Dependency factory enforcing one of allowed_roles on the current user."""

    role_set = set(allowed_roles)

    def _guard(current_user: User = Depends(get_current_user)) -> User:
        enforce_roles(current_user, role_set)
        return current_user

    return _guard
