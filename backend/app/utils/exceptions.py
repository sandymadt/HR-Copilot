"""Domain exceptions and consistent JSON error handler."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import FastAPI


class AppException(Exception):
    """Base domain exception mapped to a structured JSON error payload."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(AppException):
    """Raised when a requested entity does not exist (404)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=404)


class ConflictError(AppException):
    """Raised when a unique constraint or state conflict occurs (409)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=409)


class BusinessRuleError(AppException):
    """Raised when domain validation or business invariants fail (422)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=422)


class UnauthorizedActionError(AppException):
    """Raised when a caller is forbidden or unauthenticated (403/401)."""

    def __init__(
        self,
        message: str = "You are not authorized to perform this action.",
        status_code: int = 403,
    ) -> None:
        super().__init__(message, status_code=status_code)


def register_exception_handlers(app: "FastAPI") -> None:
    """Register global handler converting AppException into {"error": ...}."""
    from fastapi import Request
    from fastapi.responses import JSONResponse

    @app.exception_handler(AppException)
    async def handle_app_exception(_request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.message},
        )
