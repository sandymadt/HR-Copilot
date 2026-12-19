"""Anthropic AsyncAnthropic provider adapter normalizing Messages tool_use calling."""

import json
from typing import Any, Optional

from anthropic import AsyncAnthropic, RateLimitError

from app.config import get_settings
from app.providers.base import LLMProvider, LLMResponse, ToolCall
from app.utils.exceptions import AppException


class AnthropicProvider(LLMProvider):
    """Adapter for Anthropic Claude models using `AsyncAnthropic.messages.create`."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        settings = get_settings()
        resolved_key = api_key if api_key is not None else settings.anthropic_api_key
        if not resolved_key:
            raise RuntimeError("ANTHROPIC_API_KEY is required when LLM_PROVIDER='anthropic'.")
        self.model = model or settings.anthropic_model
        self.client = AsyncAnthropic(api_key=resolved_key)

    @staticmethod
    def _to_anthropic_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "name": t["name"],
                "description": t.get("description", ""),
                "input_schema": t.get("parameters", {"type": "object", "properties": {}}),
            }
            for t in tools
        ]

    @staticmethod
    def _to_anthropic_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        formatted: list[dict[str, Any]] = []
        pending_tool_results: list[dict[str, Any]] = []

        def _flush_tool_results() -> None:
            if pending_tool_results:
                formatted.append({"role": "user", "content": list(pending_tool_results)})
                pending_tool_results.clear()

        for msg in messages:
            role = msg.get("role", "user")
            if role == "tool":
                pending_tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": msg.get("tool_call_id", ""),
                        "content": msg.get("content", ""),
                    }
                )
                continue

            _flush_tool_results()
            if role == "assistant" and msg.get("tool_calls"):
                blocks: list[dict[str, Any]] = []
                if msg.get("content"):
                    blocks.append({"type": "text", "text": str(msg["content"])})
                for tc in msg["tool_calls"]:
                    blocks.append(
                        {
                            "type": "tool_use",
                            "id": tc["id"],
                            "name": tc["name"],
                            "input": tc.get("arguments", {}),
                        }
                    )
                formatted.append({"role": "assistant", "content": blocks})
            else:
                content = msg.get("content", "")
                if not isinstance(content, str):
                    content = json.dumps(content)
                formatted.append(
                    {"role": "assistant" if role == "assistant" else "user", "content": content}
                )

        _flush_tool_results()
        return formatted

    async def chat(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        anthropic_messages = self._to_anthropic_messages(messages)
        anthropic_tools = self._to_anthropic_tools(tools) if tools else []
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=system_prompt,
                messages=anthropic_messages,  # type: ignore[arg-type]
                tools=anthropic_tools,  # type: ignore[arg-type]
            )
        except RateLimitError as exc:
            raise AppException(
                "Anthropic rate limit exceeded. Please try again shortly.",
                status_code=429,
            ) from exc

        text_parts: list[str] = []
        tool_calls: list[ToolCall] = []
        for block in response.content:
            btype = getattr(block, "type", None)
            if btype == "text":
                text_parts.append(getattr(block, "text", ""))
            elif btype == "tool_use":
                tool_calls.append(
                    ToolCall(
                        id=getattr(block, "id", ""),
                        name=getattr(block, "name", ""),
                        arguments=dict(getattr(block, "input", {}) or {}),
                    )
                )

        return LLMResponse(text="\n".join(text_parts).strip(), tool_calls=tool_calls, raw=response)
