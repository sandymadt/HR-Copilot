"""OpenAI AsyncOpenAI provider adapter normalizing Chat Completions tool calling."""

import json
from typing import Any, Optional, cast

from openai import AsyncOpenAI, RateLimitError

from app.config import get_settings
from app.providers.base import LLMProvider, LLMResponse, ToolCall
from app.utils.exceptions import AppException


class OpenAIProvider(LLMProvider):
    """Adapter for OpenAI GPT models using `AsyncOpenAI.chat.completions.create`."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        settings = get_settings()
        resolved_key = api_key if api_key is not None else settings.openai_api_key
        if not resolved_key:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER='openai'.")
        self.model = model or settings.openai_model
        self.client = AsyncOpenAI(api_key=resolved_key)

    @staticmethod
    def _to_openai_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "parameters": t.get("parameters", {"type": "object", "properties": {}}),
                },
            }
            for t in tools
        ]

    @staticmethod
    def _to_openai_messages(
        system_prompt: str, messages: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        formatted: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for msg in messages:
            role = msg.get("role", "user")
            if role == "assistant" and msg.get("tool_calls"):
                formatted.append(
                    {
                        "role": "assistant",
                        "content": msg.get("content") or "",
                        "tool_calls": [
                            {
                                "id": tc["id"],
                                "type": "function",
                                "function": {
                                    "name": tc["name"],
                                    "arguments": json.dumps(tc.get("arguments", {})),
                                },
                            }
                            for tc in msg["tool_calls"]
                        ],
                    }
                )
            elif role == "tool":
                formatted.append(
                    {
                        "role": "tool",
                        "tool_call_id": msg.get("tool_call_id", ""),
                        "content": msg.get("content", ""),
                    }
                )
            else:
                formatted.append({"role": role, "content": str(msg.get("content", ""))})
        return formatted

    async def chat(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        openai_messages = self._to_openai_messages(system_prompt, messages)
        try:
            if tools:
                openai_tools = self._to_openai_tools(tools)
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=cast(Any, openai_messages),
                    tools=cast(Any, openai_tools),
                    tool_choice="auto",
                )
            else:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=cast(Any, openai_messages),
                )
        except RateLimitError as exc:
            raise AppException(
                "OpenAI rate limit exceeded. Please try again shortly.",
                status_code=429,
            ) from exc

        message = response.choices[0].message
        tool_calls: list[ToolCall] = []
        for tc in getattr(message, "tool_calls", None) or []:
            raw_args = tc.function.arguments
            parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            tool_calls.append(
                ToolCall(id=tc.id, name=tc.function.name, arguments=parsed_args)
            )
        return LLMResponse(text=message.content or "", tool_calls=tool_calls, raw=response)
