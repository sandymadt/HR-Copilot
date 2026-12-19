"""Health check route."""

from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
async def health_check() -> dict[str, str]:
    """Liveness check endpoint."""
    return {"status": "ok"}
