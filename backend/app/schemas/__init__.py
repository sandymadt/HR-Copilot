"""Pydantic request and response schemas package."""

from app.schemas.ai import (
    ChatMessageResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionResponse,
    PolicyCreate,
    PolicyResponse,
    PolicySearchResult,
    ToolExecutionResult,
)
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    DepartmentBreakdown,
    HeadcountMetric,
    LeaveTrendPoint,
)
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
    UserRoleUpdate,
)
from app.schemas.employee import (
    DepartmentCreate,
    DepartmentResponse,
    EmployeeCreate,
    EmployeeListResponse,
    EmployeeResponse,
    EmployeeUpdate,
    OnboardingTaskCreate,
    OnboardingTaskResponse,
    OnboardingTaskUpdate,
)
from app.schemas.leave import (
    LeaveBalanceResponse,
    LeaveRequestCreate,
    LeaveRequestResponse,
    LeaveReviewRequest,
)

__all__ = [
    "AnalyticsOverviewResponse",
    "ChatMessageResponse",
    "ChatRequest",
    "ChatResponse",
    "ChatSessionResponse",
    "DepartmentBreakdown",
    "DepartmentCreate",
    "DepartmentResponse",
    "EmployeeCreate",
    "EmployeeListResponse",
    "EmployeeResponse",
    "EmployeeUpdate",
    "HeadcountMetric",
    "LeaveBalanceResponse",
    "LeaveRequestCreate",
    "LeaveRequestResponse",
    "LeaveReviewRequest",
    "LeaveTrendPoint",
    "LoginRequest",
    "OnboardingTaskCreate",
    "OnboardingTaskResponse",
    "OnboardingTaskUpdate",
    "PolicyCreate",
    "PolicyResponse",
    "PolicySearchResult",
    "RefreshRequest",
    "RegisterRequest",
    "TokenResponse",
    "ToolExecutionResult",
    "UserResponse",
    "UserRoleUpdate",
]
