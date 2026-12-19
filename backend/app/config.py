"""Application settings powered by pydantic-settings.

Mentor note:
Centralizing all environment variables in one frozen Settings object makes
configuration explicit, type-checked at startup, and easy to override in tests.
When DEBUG is False, we refuse to boot with placeholder JWT secrets so
insecure deployments fail fast.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULT_SECRETS = {
    "",
    "change-me",
    "secret",
    "dev-only-insecure-secret-replace-before-production",
    "change-me-in-production-super-secret-key",
}


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "HR Copilot"
    app_env: str = "development"
    debug: bool = True
    api_prefix: str = "/api"
    cors_origins: list[str] = Field(
        default=[
            "http://localhost:5173",
            "http://localhost:3000",
            "http://localhost",
        ]
    )

    # Database (SQLAlchemy 2.0 async)
    database_url: str = "postgresql+asyncpg://hrcopilot:hrcopilot@localhost:5432/hr_copilot"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 300

    # Security & JWT
    jwt_secret_key: str = "dev-only-insecure-secret-replace-before-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    rate_limit_auth_per_minute: int = 20
    rate_limit_ai_per_minute: int = 30

    # LLM Providers
    llm_provider: Literal["openai", "anthropic"] = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-sonnet-20241022"

    # RAG settings
    rag_chunk_size: int = 500
    rag_chunk_overlap: int = 100

    # Logging
    log_level: str = "INFO"

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        """Refuse non-debug startup with a weak or placeholder JWT secret."""
        if not self.debug and (
            self.jwt_secret_key in INSECURE_DEFAULT_SECRETS or len(self.jwt_secret_key) < 24
        ):
            raise ValueError(
                "Unsafe JWT_SECRET_KEY configured with DEBUG=false. "
                "Provide a strong secret of at least 24 characters."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
