"""FastAPI application factory for HR Copilot.

Mentor note:
Using a `create_app()` factory cleanly isolates app instantiation from module
import side effects, allowing tests to override dependencies and inspect routes
per test case.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.health import router as health_router
from app.config import get_settings
from app.redis_client import close_redis_pool
from app.utils.exceptions import register_exception_handlers
from app.utils.logging import configure_logging


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    yield
    await close_redis_pool()


def create_app() -> FastAPI:
    """Construct and configure the HR Copilot FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="2.0.0",
        description="Enterprise HR Copilot powered by FastAPI, FastMCP, and LLM Tool Calling.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(health_router, prefix=settings.api_prefix)
    return app


app = create_app()
