"""Authentication and Admin User Management routes."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RoleGuard, auth_rate_limit, get_current_user
from app.database import get_db
from app.models.user import User
from app.redis_client import get_redis
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenPair,
    UserOut,
    UserRoleUpdate,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=TokenPair, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    _rate: None = Depends(auth_rate_limit),
    db: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> TokenPair:
    ip = request.client.host if request.client else None
    return await AuthService(db, redis).register(payload, ip_address=ip)


@router.post("/login", response_model=TokenPair)
async def login(
    payload: LoginRequest,
    request: Request,
    _rate: None = Depends(auth_rate_limit),
    db: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> TokenPair:
    ip = request.client.host if request.client else None
    return await AuthService(db, redis).login(payload, ip_address=ip)


@router.post("/refresh", response_model=TokenPair)
async def refresh(
    refresh_token: str = Query(..., min_length=10),
    db: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> TokenPair:
    return await AuthService(db, redis).refresh(refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    refresh_token: str = Query(..., min_length=10),
    db: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> Response:
    await AuthService(db, redis).logout(refresh_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.get("/users", response_model=list[UserOut])
async def list_users(
    _admin: User = Depends(RoleGuard("ADMIN")),
    db: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> list[UserOut]:
    return await AuthService(db, redis).list_users()


@router.patch("/users/{user_id}/role", response_model=UserOut)
async def update_user_role(
    user_id: UUID,
    payload: UserRoleUpdate,
    admin: User = Depends(RoleGuard("ADMIN")),
    db: AsyncSession = Depends(get_db),
    redis: Any = Depends(get_redis),
) -> UserOut:
    return await AuthService(db, redis).update_user_role(user_id, payload, actor_id=admin.id)
