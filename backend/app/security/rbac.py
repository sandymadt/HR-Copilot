"""Hierarchical Role-Based Access Control (RBAC) guards."""

from app.models.user import User
from app.utils.exceptions import UnauthorizedActionError

ROLE_RANK: dict[str, int] = {
    "EMPLOYEE": 1,
    "HR_EXECUTIVE": 2,
    "HR_MANAGER": 3,
    "ADMIN": 4,
}


def has_min_role(user: User, min_role: str) -> bool:
    """Return True if an active user meets or exceeds min_role in ROLE_RANK."""
    if not user.is_active:
        return False
    return ROLE_RANK.get(user.role, 0) >= ROLE_RANK.get(min_role, 999)


def enforce_min_role(user: User, min_role: str) -> None:
    """Raise 403 UnauthorizedActionError if user's rank is below min_role."""
    if not has_min_role(user, min_role):
        raise UnauthorizedActionError(f"Requires role '{min_role}' or higher.")
