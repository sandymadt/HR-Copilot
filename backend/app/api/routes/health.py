"""Health and readiness endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.redis_client import get_redis_client

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
def liveness() -> dict[str, str]:
    """Basic liveness probe."""
    return {"status": "ok", "service": "hr-copilot-api"}


@router.get("/ready")
def readiness(db: Session = Depends(get_db)) -> dict[str, object]:
    """Readiness probe verifying PostgreSQL/SQLite and Redis connectivity."""
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    redis_ok = get_redis_client().is_redis_connected
    return {
        "status": "ready" if db_ok else "degraded",
        "database": "connected" if db_ok else "error",
        "redis": "connected" if redis_ok else "fallback_memory",
    }
