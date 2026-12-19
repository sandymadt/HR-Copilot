"""Pydantic schemas for HR Policies and RAG search."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    category: str
    content: str
    file_path: Optional[str] = None
    created_at: datetime


class PolicyResult(BaseModel):
    policy_id: UUID
    title: str
    category: str
    snippet: str
    score: float


class PolicyQuestion(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=10)


class PolicyAnswer(BaseModel):
    answer: str
    in_knowledge_base: bool
    sources: list[PolicyResult] = Field(default_factory=list)
