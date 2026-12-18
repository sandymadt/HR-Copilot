"""AI Copilot chat and HR Policy Library (RAG) routes."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.agent import HRCopilotAgent
from app.api.deps import get_current_user, require_roles
from app.database import get_db
from app.models.chat_session import ChatMessage, ChatSession
from app.models.user import User
from app.schemas.ai import (
    ChatMessageResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionResponse,
    PolicyCreate,
    PolicyResponse,
    PolicySearchResult,
    ToolExecutionResult,
)
from app.services.policy_service import PolicyService
from app.utils.exceptions import NotFoundError

router = APIRouter(prefix="/ai", tags=["AI Copilot"])
policies_router = APIRouter(prefix="/policies", tags=["HR Policies"])


@router.post("/chat", response_model=ChatResponse)
async def chat_with_copilot(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    agent = HRCopilotAgent(db)
    return await agent.handle_message(
        user=current_user,
        message=payload.message,
        session_id=payload.session_id,
    )


@router.get("/sessions", response_model=list[ChatSessionResponse])
def list_chat_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChatSessionResponse]:
    sessions = list(
        db.scalars(
            select(ChatSession)
            .where(ChatSession.user_id == current_user.id)
            .order_by(ChatSession.updated_at.desc())
        ).all()
    )
    return [ChatSessionResponse.model_validate(s) for s in sessions]


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageResponse])
def get_session_messages(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChatMessageResponse]:
    session = db.scalar(
        select(ChatSession).where(
            ChatSession.id == session_id,
            ChatSession.user_id == current_user.id,
        )
    )
    if not session:
        raise NotFoundError("ChatSession", session_id)

    messages = list(
        db.scalars(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
        ).all()
    )
    output: list[ChatMessageResponse] = []
    for msg in messages:
        tool_calls: list[ToolExecutionResult] = []
        if msg.tool_calls_json:
            try:
                parsed = json.loads(msg.tool_calls_json)
                tool_calls = [ToolExecutionResult.model_validate(item) for item in parsed]
            except Exception:
                tool_calls = []
        output.append(
            ChatMessageResponse(
                id=msg.id,
                session_id=msg.session_id,
                role=msg.role,
                content=msg.content,
                tool_calls=tool_calls,
                created_at=msg.created_at,
            )
        )
    return output


@policies_router.get("", response_model=list[PolicyResponse])
def list_policies(
    category: Optional[str] = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PolicyResponse]:
    policies = PolicyService(db).list_policies(category=category)
    return [PolicyResponse.model_validate(p) for p in policies]


@policies_router.get("/search", response_model=list[PolicySearchResult])
def search_policies(
    q: str = Query(..., min_length=1),
    top_k: int = Query(default=3, ge=1, le=10),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PolicySearchResult]:
    return PolicyService(db).search_policies(query=q, top_k=top_k)


@policies_router.post("", response_model=PolicyResponse, status_code=status.HTTP_201_CREATED)
def create_policy(
    payload: PolicyCreate,
    current_user: User = Depends(require_roles("admin", "hr_manager")),
    db: Session = Depends(get_db),
) -> PolicyResponse:
    policy = PolicyService(db).create_policy(payload, updated_by=current_user.email)
    return PolicyResponse.model_validate(policy)
