"""FastAPI API router aggregation."""

from fastapi import APIRouter


def __getattr__(name: str) -> APIRouter:
    if name != "api_router":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    from app.api.routes.ai import policies_router
    from app.api.routes.ai import router as ai_router
    from app.api.routes.analytics import router as analytics_router
    from app.api.routes.auth import router as auth_router
    from app.api.routes.employees import onboarding_router
    from app.api.routes.employees import router as employees_router
    from app.api.routes.health import router as health_router
    from app.api.routes.leaves import router as leaves_router

    api_router = APIRouter()
    api_router.include_router(health_router)
    api_router.include_router(auth_router)
    api_router.include_router(employees_router)
    api_router.include_router(onboarding_router)
    api_router.include_router(leaves_router)
    api_router.include_router(analytics_router)
    api_router.include_router(ai_router)
    api_router.include_router(policies_router)
    globals()[name] = api_router
    return api_router
