"""OpenAI LLM provider adapter."""

from typing import Optional

import httpx

from app.config import get_settings
from app.providers.base import LLMMessage, LLMProvider, LLMResponse


class OpenAIProvider(LLMProvider):
    """Calls OpenAI Chat Completions API via httpx."""

    API_URL = "https://api.openai.com/v1/chat/completions"

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.openai_api_key
        self.model = model or settings.openai_model

    async def generate(
        self,
        system_prompt: str,
        messages: list[LLMMessage],
        temperature: float = 0.2,
    ) -> LLMResponse:
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured.")

        payload_messages = [{"role": "system", "content": system_prompt}]
        payload_messages.extend({"role": m.role, "content": m.content} for m in messages)

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                self.API_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": payload_messages,
                    "temperature": temperature,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return LLMResponse(content=content, model=self.model, usage=usage, raw=data)
