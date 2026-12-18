"""Anthropic Claude LLM provider adapter."""

from typing import Optional

import httpx

from app.config import get_settings
from app.providers.base import LLMMessage, LLMProvider, LLMResponse


class AnthropicProvider(LLMProvider):
    """Calls Anthropic Messages API via httpx."""

    API_URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.anthropic_api_key
        self.model = model or settings.anthropic_model

    async def generate(
        self,
        system_prompt: str,
        messages: list[LLMMessage],
        temperature: float = 0.2,
    ) -> LLMResponse:
        if not self.api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not configured.")

        payload_messages = [
            {"role": "user" if m.role == "user" else "assistant", "content": m.content}
            for m in messages
        ]

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                self.API_URL,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "system": system_prompt,
                    "messages": payload_messages,
                    "max_tokens": 1024,
                    "temperature": temperature,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        blocks = data.get("content", [])
        text = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
        return LLMResponse(content=text, model=self.model, usage=data.get("usage", {}), raw=data)
