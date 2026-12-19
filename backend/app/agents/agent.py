"""HRAgent orchestration loop with tool calling, deduplication, and confirmation gate.

Mentor note:
Notice that HRAgent never imports `openai` or `anthropic` directly — it talks
exclusively to `LLMProvider` and `InProcessMCPClient`. Sensitive mutations
(`create_employee`, `update_employee`, `approve_leave`, `reject_leave`) pause
with `needs_confirmation=True` and never execute until the client sends back
`confirmed=True`.
"""

import json
import logging
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.mcp_client import InProcessMCPClient, get_mcp_client
from app.models.chat_session import ChatSession
from app.models.user import User
from app.providers.base import LLMProvider, ToolCall
from app.schemas.ai import ChatResponse

logger = logging.getLogger(__name__)

MAX_ITERATIONS = 5

DEFAULT_SUGGESTIONS = [
    "How many employees work in Engineering?",
    "Show pending leave approvals",
    "What is the leave balance of EMP001?",
    "Generate a monthly HR summary for this month",
]

SYSTEM_PROMPT = (
    "You are HR Copilot, an enterprise HR assistant. Use the provided MCP tools to inspect "
    "employee records, leave balances, onboarding checklists, HR analytics, and policies. "
    "Never invent employee data or policy rules. If search_hr_policies returns empty results, "
    "explicitly state that the policy information is unavailable in the knowledge base."
)


def _tool_signature(name: str, arguments: dict[str, Any]) -> str:
    return f"{name}:{json.dumps(arguments, sort_keys=True, default=str)}"


class HRAgent:
    """Orchestrates multi-step LLM tool calling with human-in-the-loop safety."""

    def __init__(
        self,
        db: AsyncSession,
        provider: LLMProvider,
        mcp_client: Optional[InProcessMCPClient] = None,
    ) -> None:
        self.db = db
        self.provider = provider
        self.mcp = mcp_client or get_mcp_client(db)

    async def _get_or_create_session(
        self, user: User, session_id: Optional[UUID], first_message: str
    ) -> ChatSession:
        if session_id is not None:
            session = await self.db.scalar(
                select(ChatSession).where(
                    ChatSession.id == session_id,
                    ChatSession.user_id == user.id,
                )
            )
            if session is not None:
                return session

        session = ChatSession(
            user_id=user.id,
            title=first_message.strip()[:80] or "HR Copilot Session",
            messages=[],
        )
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)
        return session

    @staticmethod
    def _extract_pending_calls(
        history: Optional[list[dict[str, Any]]],
        session_messages: list[dict[str, Any]],
    ) -> list[ToolCall]:
        """Find unresolved sensitive tool calls from request history or persisted session."""
        for source in (history or [], session_messages):
            for msg in reversed(source):
                if msg.get("role") == "assistant" and msg.get("pending_confirmation"):
                    raw_calls = msg.get("tool_calls") or []
                    return [
                        ToolCall(
                            id=str(tc.get("id", "pending-1")),
                            name=str(tc["name"]),
                            arguments=dict(tc.get("arguments") or {}),
                        )
                        for tc in raw_calls
                        if "name" in tc
                    ]
        return []

    async def respond(
        self,
        *,
        user: User,
        message: str,
        history: Optional[list[dict[str, Any]]] = None,
        session_id: Optional[UUID] = None,
        confirmed: bool = False,
    ) -> ChatResponse:
        session = await self._get_or_create_session(user, session_id, message)
        persisted = list(session.messages or [])
        convo: list[dict[str, Any]] = list(history) if history is not None else list(persisted)

        tool_results: list[dict[str, Any]] = []
        seen_signatures: set[str] = set()
        tools = self.mcp.get_tool_definitions()

        # Handle confirmed execution of previously paused sensitive tool calls
        if confirmed:
            pending_calls = self._extract_pending_calls(history, persisted)
            if pending_calls:
                # Clear pending_confirmation flag in persisted messages so it runs only once
                for msg in persisted:
                    if msg.get("pending_confirmation"):
                        msg["pending_confirmation"] = False
                for msg in convo:
                    if msg.get("pending_confirmation"):
                        msg["pending_confirmation"] = False

                for tc in pending_calls:
                    res = await self.mcp.call_tool(tc.name, tc.arguments, actor_user=user)
                    tool_results.append(res)
                    tool_msg = {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": tc.name,
                        "content": json.dumps(res, default=str),
                    }
                    convo.append(tool_msg)
                    persisted.append(tool_msg)

        user_entry = {"role": "user", "content": message}
        convo.append(user_entry)
        persisted.append(user_entry)

        final_text = ""
        for _iteration in range(MAX_ITERATIONS):
            llm_resp = await self.provider.chat(
                system_prompt=SYSTEM_PROMPT,
                messages=convo,
                tools=tools,
            )

            if not llm_resp.tool_calls:
                final_text = llm_resp.text
                assistant_entry = {"role": "assistant", "content": final_text}
                persisted.append(assistant_entry)
                session.messages = persisted
                await self.db.commit()
                return ChatResponse(
                    response=final_text,
                    tool_results=tool_results,
                    needs_confirmation=False,
                    pending_actions=[],
                    session_id=session.id,
                    suggested_questions=DEFAULT_SUGGESTIONS,
                )

            # Deduplicate consecutive identical tool calls within the turn
            unique_calls: list[ToolCall] = []
            for tc in llm_resp.tool_calls:
                sig = _tool_signature(tc.name, tc.arguments)
                if sig in seen_signatures:
                    logger.info("Skipping duplicate tool call %s", sig)
                    continue
                seen_signatures.add(sig)
                unique_calls.append(tc)

            if not unique_calls:
                final_text = llm_resp.text or "Completed requested checks."
                break

            serialized_calls = [
                {"id": tc.id, "name": tc.name, "arguments": tc.arguments}
                for tc in unique_calls
            ]

            # Human-in-the-loop confirmation gate for sensitive tools
            sensitive_requested = [tc for tc in unique_calls if self.mcp.is_sensitive(tc.name)]
            if sensitive_requested and not confirmed:
                action_names = ", ".join(tc.name for tc in sensitive_requested)
                confirm_msg = (
                    llm_resp.text
                    or f"Please confirm execution of sensitive action(s): {action_names}."
                )
                pending_entry = {
                    "role": "assistant",
                    "content": confirm_msg,
                    "tool_calls": serialized_calls,
                    "pending_confirmation": True,
                }
                persisted.append(pending_entry)
                session.messages = persisted
                await self.db.commit()
                return ChatResponse(
                    response=confirm_msg,
                    tool_results=tool_results,
                    needs_confirmation=True,
                    pending_actions=serialized_calls,
                    session_id=session.id,
                    suggested_questions=DEFAULT_SUGGESTIONS,
                )

            assistant_tool_msg = {
                "role": "assistant",
                "content": llm_resp.text or "",
                "tool_calls": serialized_calls,
            }
            convo.append(assistant_tool_msg)
            persisted.append(assistant_tool_msg)

            for tc in unique_calls:
                res = await self.mcp.call_tool(tc.name, tc.arguments, actor_user=user)
                tool_results.append(res)
                tool_msg = {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": tc.name,
                    "content": json.dumps(res, default=str),
                }
                convo.append(tool_msg)
                persisted.append(tool_msg)

            # Only allow confirmed flag to authorize the single pending batch
            confirmed = False

        if not final_text:
            final_text = (
                "Reached maximum tool-calling steps. Please review the structured tool outputs."
            )
        persisted.append({"role": "assistant", "content": final_text})
        session.messages = persisted
        await self.db.commit()
        return ChatResponse(
            response=final_text,
            tool_results=tool_results,
            needs_confirmation=False,
            pending_actions=[],
            session_id=session.id,
            suggested_questions=DEFAULT_SUGGESTIONS,
        )
