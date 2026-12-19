"""AI Copilot Chat and Policy Q&A routes."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.agent import HRAgent
from app.agents.mcp_client import get_mcp_client
from app.api.deps import ai_rate_limit, get_current_user
from app.database import get_db
from app.models.chat_session import ChatSession
from app.models.user import User
from app.providers import get_provider
from app.schemas.ai import ChatRequest, ChatResponse, ChatSessionOut
from app.schemas.policy import PolicyAnswer, PolicyQuestion
from app.services.policy_service import PolicyService
from app.utils.exceptions import NotFoundError

router = APIRouter(prefix="/ai", tags=["AI Copilot"])


@router.post("/chat", response_model=ChatResponse)
async def chat_with_copilot(
    payload: ChatRequest,
    _rate: None = Depends(ai_rate_limit),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    provider = get_provider()
    agent = HRAgent(db=db, provider=provider, mcp_client=get_mcp_client(db))
    return await agent.respond(
        user=current_user,
        message=payload.message,
        history=payload.history,
        session_id=payload.session_id,
        confirmed=payload.confirmed,
    )


@router.post("/ask-policy", response_model=PolicyAnswer)
async def ask_policy(
    payload: PolicyQuestion,
    _rate: None = Depends(ai_rate_limit),
    _current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PolicyAnswer:
    return await PolicyService(db).answer_policy_question(
        question=payload.question,
        top_k=payload.top_k,
    )


@router.get("/sessions", response_model=list[ChatSessionOut])
async def list_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChatSessionOut]:
    stmt = (
        select(ChatSession)
        .where(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
    )
    sessions = list((await db.scalars(stmt)).all())
    return [ChatSessionOut.model_validate(s) for s in sessions]


@router.get("/sessions/{session_id}", response_model=ChatSessionOut)
async def get_session(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatSessionOut:
    session = await db.scalar(
        select(ChatSession).where(
            ChatSession.id == session_id,
            ChatSession.user_id == current_user.id,
        )
    )
    if not session:
        raise NotFoundError(f"ChatSession '{session_id}' not found.")
    return ChatSessionOut.model_validate(session)
