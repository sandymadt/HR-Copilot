"""Role-Based Access Control (RBAC) helpers."""

from app.models.user import User
from app.utils.exceptions import ForbiddenError

HR_ADMIN_ROLES = {"admin", "hr_manager"}
APPROVER_ROLES = {"admin", "hr_manager", "manager"}
ALL_ROLES = {"admin", "hr_manager", "manager", "employee"}


def has_role(user: User, allowed_roles: set[str]) -> bool:
    """Return True if the active user holds one of allowed_roles."""
    return user.is_active and user.role in allowed_roles


def enforce_roles(user: User, allowed_roles: set[str], message: str = "") -> None:
    """Raise ForbiddenError if user does not hold one of allowed_roles."""
    if not has_role(user, allowed_roles):
        detail = message or f"Requires one of roles: {', '.join(sorted(allowed_roles))}."
        raise ForbiddenError(detail)
