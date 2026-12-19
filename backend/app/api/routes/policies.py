"""HR Policy RAG upload and listing routes."""

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RoleGuard, get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.policy import PolicyOut
from app.services.policy_service import PolicyService

router = APIRouter(prefix="/policies", tags=["Policies"])


@router.post("/upload", response_model=PolicyOut, status_code=status.HTTP_201_CREATED)
async def upload_policy(
    file: UploadFile = File(...),
    title: str = Form(...),
    category: str = Form("General"),
    current_user: User = Depends(RoleGuard("HR_MANAGER")),
    db: AsyncSession = Depends(get_db),
) -> PolicyOut:
    raw_bytes = await file.read()
    filename = file.filename or "policy.txt"
    return await PolicyService(db).ingest_policy(
        title=title,
        category=category,
        raw_bytes=raw_bytes,
        filename=filename,
        actor_id=current_user.id,
    )


@router.get("", response_model=list[PolicyOut])
async def list_policies(
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PolicyOut]:
    return await PolicyService(db).list_policies()
