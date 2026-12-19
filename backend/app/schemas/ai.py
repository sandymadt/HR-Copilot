"""Pydantic schemas for AI Copilot Chat and Session history."""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: Optional[list[dict[str, Any]]] = None
    session_id: Optional[UUID] = None
    confirmed: bool = False


class ChatResponse(BaseModel):
    response: str
    tool_results: list[dict[str, Any]] = Field(default_factory=list)
    needs_confirmation: bool = False
    pending_actions: list[dict[str, Any]] = Field(default_factory=list)
    session_id: UUID
    suggested_questions: list[str] = Field(default_factory=list)


class ChatSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    messages: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
