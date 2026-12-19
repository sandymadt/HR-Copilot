"""Domain exceptions and consistent JSON error handler."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class AppException(Exception):
    """Base domain exception mapped to a structured JSON error payload."""

    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(AppException):
    """Raised when a requested entity does not exist (404)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=status.HTTP_404_NOT_FOUND)


class ConflictError(AppException):
    """Raised when a unique constraint or state conflict occurs (409)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=status.HTTP_409_CONFLICT)


class BusinessRuleError(AppException):
    """Raised when domain validation or business invariants fail (422)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)


class UnauthorizedActionError(AppException):
    """Raised when a caller is forbidden or unauthenticated (403/401)."""

    def __init__(
        self,
        message: str = "You are not authorized to perform this action.",
        status_code: int = status.HTTP_403_FORBIDDEN,
    ) -> None:
        super().__init__(message, status_code=status_code)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global handler converting AppException into {"error": ...}."""

    @app.exception_handler(AppException)
    async def handle_app_exception(_request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.message},
        )
