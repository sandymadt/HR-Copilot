"""Abstract base class and data types for LLM providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class LLMMessage:
    role: str
    content: str


@dataclass
class LLMResponse:
    content: str
    model: str
    usage: dict[str, int] = field(default_factory=dict)
    raw: Optional[Any] = None


class LLMProvider(ABC):
    """Abstract adapter interface for chat-completion LLM backends."""

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        messages: list[LLMMessage],
        temperature: float = 0.2,
    ) -> LLMResponse:
        """Generate a completion given a system prompt and conversation history."""
