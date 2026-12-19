"""LLM provider factory selecting OpenAI or Anthropic based on LLM_PROVIDER."""

from typing import Optional

from app.config import get_settings
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.base import LLMProvider, LLMResponse, ToolCall
from app.providers.openai_provider import OpenAIProvider

__all__ = [
    "AnthropicProvider",
    "LLMProvider",
    "LLMResponse",
    "OpenAIProvider",
    "ToolCall",
    "get_provider",
]


def get_provider(provider_name: Optional[str] = None) -> LLMProvider:
    """Instantiate configured LLMProvider; raises RuntimeError if key or name invalid."""
    settings = get_settings()
    selected = (provider_name or settings.llm_provider).strip().lower()
    if selected == "openai":
        return OpenAIProvider()
    if selected == "anthropic":
        return AnthropicProvider()
    raise RuntimeError(f"Unsupported LLM_PROVIDER '{selected}'. Use 'openai' or 'anthropic'.")
