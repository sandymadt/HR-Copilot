"""Abstract LLMProvider interface and normalized response types."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ToolCall:
    """Normalized representation of an LLM tool invocation request."""

    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass
class LLMResponse:
    """Normalized completion returned by all provider adapters."""

    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw: Optional[Any] = None


class LLMProvider(ABC):
    """Vendor-neutral interface for tool-capable chat models."""

    @abstractmethod
    async def chat(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        """Send messages + neutral JSON-schema tool definitions and return normalized LLMResponse."""
