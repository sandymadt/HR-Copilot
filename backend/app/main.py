"""FastAPI application entry point for HR-Copilot."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401 - ensure ORM models are registered on Base.metadata
from app.api import api_router
from app.config import get_settings
from app.database import Base, engine
from app.utils.exceptions import register_exception_handlers
from app.utils.logging import configure_logging


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize logging and ensure schema metadata exists in dev mode."""
    configure_logging()
    settings = get_settings()
    if settings.app_env == "development":
        Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="AI-powered HR Copilot with FastAPI, MCP tools, and Policy RAG.",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)
    application.include_router(api_router, prefix=settings.api_v1_prefix)
    return application


app = create_app()
