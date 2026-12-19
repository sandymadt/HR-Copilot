"""Async authentication service with Redis refresh-token rotation.

Mentor note:
Storing each refresh token's `jti` in Redis with an expiration matching the
JWT TTL allows immediate revocation on `/auth/logout` and single-use rotation
on `/auth/refresh`: replaying a previously used refresh token fails because its
`jti` was deleted on the first refresh.
"""

from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenPair, UserOut, UserRoleUpdate
from app.security.audit import log_audit
from app.security.jwt import create_access_token, create_refresh_token, decode_token
from app.security.password import hash_password, verify_password
from app.utils.exceptions import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    UnauthorizedActionError,
)


class AuthService:
    """Handles registration, login, token rotation, logout, and admin user role updates."""

    REFRESH_KEY_PREFIX = "refresh:"

    def __init__(self, db: AsyncSession, redis: Any) -> None:
        self.db = db
        self.redis = redis
        self.settings = get_settings()

    def _refresh_ttl_seconds(self) -> int:
        return self.settings.refresh_token_expire_days * 86400

    async def _issue_token_pair(self, user: User) -> TokenPair:
        access_token = create_access_token(
            subject=str(user.id),
            role=user.role,
            extra_claims={"email": user.email},
        )
        refresh_token, jti = create_refresh_token(subject=str(user.id), role=user.role)
        await self.redis.set(
            f"{self.REFRESH_KEY_PREFIX}{jti}",
            str(user.id),
            ex=self._refresh_ttl_seconds(),
        )
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserOut.model_validate(user),
        )

    async def register(
        self, payload: RegisterRequest, ip_address: Optional[str] = None
    ) -> TokenPair:
        normalized_email = payload.email.strip().lower()
        existing = await self.db.scalar(select(User).where(User.email == normalized_email))
        if existing:
            raise ConflictError(f"User with email '{normalized_email}' already exists.")

        user = User(
            email=normalized_email,
            hashed_password=hash_password(payload.password),
            role=payload.role,
            is_active=True,
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)

        await log_audit(
            self.db,
            actor_id=user.id,
            action="auth.register",
            entity_type="user",
            entity_id=str(user.id),
            details={"email": user.email, "role": user.role},
            ip_address=ip_address,
        )
        await self.db.commit()
        return await self._issue_token_pair(user)

    async def login(self, payload: LoginRequest, ip_address: Optional[str] = None) -> TokenPair:
        normalized_email = payload.email.strip().lower()
        user = await self.db.scalar(select(User).where(User.email == normalized_email))
        if not user or not verify_password(payload.password, user.hashed_password):
            raise BusinessRuleError("Invalid email or password.")
        if not user.is_active:
            raise UnauthorizedActionError("User account is deactivated.")

        await log_audit(
            self.db,
            actor_id=user.id,
            action="auth.login",
            entity_type="user",
            entity_id=str(user.id),
            ip_address=ip_address,
        )
        await self.db.commit()
        return await self._issue_token_pair(user)

    async def refresh(self, refresh_token: str) -> TokenPair:
        decoded = decode_token(refresh_token, expected_type="refresh")
        jti = decoded.get("jti")
        if not jti:
            raise UnauthorizedActionError("Refresh token missing jti claim.", status_code=401)

        redis_key = f"{self.REFRESH_KEY_PREFIX}{jti}"
        stored_user_id = await self.redis.get(redis_key)
        if not stored_user_id:
            raise UnauthorizedActionError(
                "Refresh token has been revoked or already used.",
                status_code=401,
            )

        # Single-use rotation: invalidate old jti immediately
        await self.redis.delete(redis_key)

        user = await self.db.get(User, UUID(decoded["sub"]))
        if not user or not user.is_active:
            raise UnauthorizedActionError("User account is inactive or missing.", status_code=401)
        return await self._issue_token_pair(user)

    async def logout(self, refresh_token: str) -> None:
        decoded = decode_token(refresh_token, expected_type="refresh")
        jti = decoded.get("jti")
        if jti:
            await self.redis.delete(f"{self.REFRESH_KEY_PREFIX}{jti}")

    async def list_users(self) -> list[UserOut]:
        result = await self.db.scalars(select(User).order_by(User.created_at.asc()))
        return [UserOut.model_validate(u) for u in result.all()]

    async def update_user_role(
        self, target_user_id: UUID, payload: UserRoleUpdate, actor_id: UUID
    ) -> UserOut:
        user = await self.db.get(User, target_user_id)
        if not user:
            raise NotFoundError(f"User '{target_user_id}' not found.")

        user.role = payload.role
        if payload.is_active is not None:
            user.is_active = payload.is_active

        await log_audit(
            self.db,
            actor_id=actor_id,
            action="auth.role_update",
            entity_type="user",
            entity_id=str(user.id),
            details={"role": user.role, "is_active": user.is_active},
        )
        await self.db.commit()
        await self.db.refresh(user)
        return UserOut.model_validate(user)
