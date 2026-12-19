"""Async SQLAlchemy 2.0 database engine, session factory, and portable types.

Mentor note:
Using SQLAlchemy 2.0's `Uuid` and a `Jsonb` variant (`JSON` on SQLite,
`JSONB` on PostgreSQL) allows the exact same ORM models to run on PostgreSQL 16
in production and in-memory SQLite in pytest without conditional model files.
"""

from collections.abc import AsyncGenerator

from sqlalchemy import JSON
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings

# Portable JSON column: native JSONB on PostgreSQL, standard JSON on SQLite.
Jsonb = JSON().with_variant(postgresql.JSONB(astext_type=None), "postgresql")


class Base(DeclarativeBase):
    """Declarative base for all HR Copilot ORM models."""


def _create_engine() -> AsyncEngine:
    settings = get_settings()
    return create_async_engine(
        settings.database_url,
        echo=False,
        pool_pre_ping=True,
    )


engine: AsyncEngine = _create_engine()
SessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an async SQLAlchemy session."""
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    """Create database tables from ORM metadata (primarily for local dev/testing)."""
    import app.models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
