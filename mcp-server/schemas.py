"""Pydantic I/O schemas re-exported for MCP server tools."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.schemas.analytics import HRReport  # noqa: E402
from app.schemas.employee import EmployeeOut, EmployeeSearchResult  # noqa: E402
from app.schemas.leave import LeaveBalanceOut, LeaveOut  # noqa: E402
from app.schemas.onboarding import OnboardingChecklist  # noqa: E402
from app.schemas.policy import PolicyResult  # noqa: E402

__all__ = [
    "EmployeeOut",
    "EmployeeSearchResult",
    "HRReport",
    "LeaveBalanceOut",
    "LeaveOut",
    "OnboardingChecklist",
    "PolicyResult",
]
