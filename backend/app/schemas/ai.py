"""AI Copilot, Chat, and HR Policy RAG schemas."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ToolExecutionResult(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: Any = None
    success: bool = True


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: Optional[int] = None


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    role: str
    content: str
    tool_calls: list[ToolExecutionResult] = Field(default_factory=list)
    created_at: datetime


class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime


class ChatResponse(BaseModel):
    session_id: int
    session_title: str
    reply: str
    intent: str
    tool_results: list[ToolExecutionResult] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)


class PolicyCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    category: str = Field(min_length=2, max_length=80)
    summary: str = Field(min_length=5, max_length=500)
    content: str = Field(min_length=10)
    version: str = "1.0"


class PolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    slug: str
    category: str
    summary: str
    content: str
    version: str
    is_active: bool
    updated_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class PolicySearchResult(BaseModel):
    policy: PolicyResponse
    score: float
    snippet: str
