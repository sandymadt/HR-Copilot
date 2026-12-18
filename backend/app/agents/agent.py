"""Main HR-Copilot AI agent orchestration loop."""

import json
import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.intent_parser import IntentParser, ParsedIntent
from app.agents.mcp_client import MCPToolClient
from app.config import get_settings
from app.models.chat_session import ChatMessage, ChatSession
from app.models.user import User
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.base import LLMMessage, LLMProvider
from app.providers.openai_provider import OpenAIProvider
from app.schemas.ai import ChatResponse, ToolExecutionResult
from app.services.employee_service import EmployeeService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are HR-Copilot, a helpful, accurate, and compliant enterprise HR assistant. "
    "Answer concisely using the verified tool outputs and company policy citations provided. "
    "Never invent employee data or policy rules not present in the context."
)


class HRCopilotAgent:
    """Coordinates intent detection, MCP tool calls, LLM synthesis, and chat history."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.intent_parser = IntentParser()
        self.mcp_client = MCPToolClient(db)

    def _get_provider(self) -> Optional[LLMProvider]:
        provider_name = self.settings.llm_provider.lower()
        if provider_name == "openai" and self.settings.openai_api_key:
            return OpenAIProvider()
        if provider_name == "anthropic" and self.settings.anthropic_api_key:
            return AnthropicProvider()
        return None

    def get_or_create_session(self, user: User, session_id: Optional[int], first_message: str) -> ChatSession:
        if session_id is not None:
            session = self.db.scalar(
                select(ChatSession).where(
                    ChatSession.id == session_id,
                    ChatSession.user_id == user.id,
                )
            )
            if session:
                return session

        title = first_message.strip()[:60] or "HR Copilot Session"
        session = ChatSession(user_id=user.id, title=title)
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    async def handle_message(
        self, user: User, message: str, session_id: Optional[int] = None
    ) -> ChatResponse:
        session = self.get_or_create_session(user, session_id, message)

        # Persist user message
        user_msg = ChatMessage(session_id=session.id, role="user", content=message)
        self.db.add(user_msg)
        self.db.commit()

        parsed = self.intent_parser.parse(message)
        employee = EmployeeService(self.db).get_employee_by_user_id(user.id)
        employee_id = employee.id if employee else None

        tool_results = await self._run_tools_for_intent(parsed, user, employee_id)
        citations = self._extract_citations(tool_results)

        reply = await self._synthesize_reply(session, message, parsed, tool_results, user)

        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=reply,
            tool_calls_json=json.dumps([t.model_dump() for t in tool_results], default=str),
        )
        self.db.add(assistant_msg)
        self.db.commit()

        return ChatResponse(
            session_id=session.id,
            session_title=session.title,
            reply=reply,
            intent=parsed.intent,
            tool_results=tool_results,
            citations=citations,
        )

    async def _run_tools_for_intent(
        self, parsed: ParsedIntent, user: User, employee_id: Optional[int]
    ) -> list[ToolExecutionResult]:
        results: list[ToolExecutionResult] = []
        intent = parsed.intent
        entities = parsed.entities

        if intent == "leave_balance":
            if employee_id:
                results.append(
                    await self.mcp_client.call_tool(
                        "get_leave_balance", {"employee_id": employee_id}
                    )
                )
        elif intent == "apply_leave":
            dates = entities.get("dates", [])
            if employee_id and len(dates) >= 2:
                results.append(
                    await self.mcp_client.call_tool(
                        "submit_leave_request",
                        {
                            "employee_id": employee_id,
                            "leave_type": entities.get("leave_type", "annual"),
                            "start_date": dates[0],
                            "end_date": dates[1],
                        },
                    )
                )
            elif employee_id:
                results.append(
                    await self.mcp_client.call_tool(
                        "get_leave_balance", {"employee_id": employee_id}
                    )
                )
        elif intent == "leave_status":
            args = {} if user.role in {"admin", "hr_manager", "manager"} else {"employee_id": employee_id}
            results.append(await self.mcp_client.call_tool("list_leave_requests", args))
        elif intent == "employee_lookup":
            results.append(
                await self.mcp_client.call_tool(
                    "search_employees", {"query": entities.get("query", "")}
                )
            )
        elif intent == "onboarding_status":
            args = {} if user.role in {"admin", "hr_manager"} else {"employee_id": employee_id}
            results.append(await self.mcp_client.call_tool("get_onboarding_tasks", args))
        elif intent == "analytics_summary":
            results.append(await self.mcp_client.call_tool("get_hr_analytics", {}))
        else:
            results.append(
                await self.mcp_client.call_tool(
                    "search_hr_policies", {"query": entities.get("query", "")}
                )
            )
        return results

    @staticmethod
    def _extract_citations(tool_results: list[ToolExecutionResult]) -> list[str]:
        citations: list[str] = []
        for item in tool_results:
            if item.tool_name == "search_hr_policies" and item.success and isinstance(item.result, dict):
                for match in item.result.get("matches", []):
                    title = match.get("title")
                    if title and title not in citations:
                        citations.append(title)
        return citations

    async def _synthesize_reply(
        self,
        session: ChatSession,
        message: str,
        parsed: ParsedIntent,
        tool_results: list[ToolExecutionResult],
        user: User,
    ) -> str:
        provider = self._get_provider()
        if provider is not None:
            try:
                history = [
                    LLMMessage(role=m.role, content=m.content)
                    for m in session.messages[-6:]
                    if m.role in {"user", "assistant"}
                ]
                context_block = json.dumps([t.model_dump() for t in tool_results], default=str)
                prompt_msg = LLMMessage(
                    role="user",
                    content=(
                        f"User ({user.full_name}, role={user.role}) asked: {message}\n\n"
                        f"Detected intent: {parsed.intent}\n"
                        f"Tool results JSON:\n{context_block}"
                    ),
                )
                resp = await provider.generate(
                    system_prompt=SYSTEM_PROMPT,
                    messages=[*history[:-1], prompt_msg],
                )
                if resp.content:
                    return resp.content
            except Exception as exc:
                logger.warning("External LLM call failed (%s); using deterministic fallback.", exc)

        return self._deterministic_reply(parsed, tool_results, user)

    def _deterministic_reply(
        self,
        parsed: ParsedIntent,
        tool_results: list[ToolExecutionResult],
        user: User,
    ) -> str:
        if not tool_results:
            return (
                f"Hi {user.full_name}, I didn't find an employee profile linked to your account yet. "
                "You can still ask me about HR policies, leave rules, or headcount analytics."
            )

        first = tool_results[0]
        if not first.success:
            err = first.result.get("error", "Unknown error") if isinstance(first.result, dict) else str(first.result)
            return f"I ran into an issue executing `{first.tool_name}`: {err}"

        data = first.result if isinstance(first.result, dict) else {}

        if parsed.intent == "leave_balance":
            balances = data.get("balances", [])
            lines = [
                f"- **{b['leave_type'].title()}**: {b['remaining_days']} days remaining "
                f"({b['used_days']} used of {b['total_days']})"
                for b in balances
            ]
            return "Here is your current leave balance:\n" + ("\n".join(lines) or "No balances found.")

        if parsed.intent == "apply_leave":
            if first.tool_name == "submit_leave_request":
                return (
                    f"Leave request **#{data['id']}** submitted for "
                    f"**{data['start_date']}** to **{data['end_date']}** "
                    f"({data['days_count']} business days). Current status: **{data['status']}**."
                )
            return (
                "To apply for leave via chat, please include both start and end dates in `YYYY-MM-DD` format "
                "(e.g. `Apply for annual leave from 2026-12-21 to 2026-12-23`), or use the **Leaves** page."
            )

        if parsed.intent == "leave_status":
            reqs = data.get("requests", [])
            if not reqs:
                return "There are no matching leave requests at the moment."
            lines = [
                f"- Request #{r['id']} ({r['leave_type']}): {r['start_date']} → {r['end_date']} "
                f"[{r['status']}]"
                for r in reqs[:6]
            ]
            return "Here are the latest leave requests:\n" + "\n".join(lines)

        if parsed.intent == "employee_lookup":
            emps = data.get("employees", [])
            if not emps:
                return "No employees matched your search criteria."
            lines = [
                f"- **{e['name']}** ({e['title']}, {e.get('department') or 'Unassigned'}) — {e['email']} [{e['status']}]"
                for e in emps
            ]
            return f"Found **{data.get('total', len(emps))}** matching employee(s):\n" + "\n".join(lines)

        if parsed.intent == "onboarding_status":
            tasks = data.get("tasks", [])
            if not tasks:
                return "No onboarding tasks found."
            lines = [f"- [{t['status']}] **{t['title']}** (Due: {t.get('due_date') or 'TBD'})" for t in tasks[:6]]
            return "Here is the current onboarding checklist status:\n" + "\n".join(lines)

        if parsed.intent == "analytics_summary":
            m = data.get("metrics", {})
            return (
                f"Workforce snapshot:\n"
                f"- **Total Employees**: {m.get('total_employees', 0)} "
                f"({m.get('active_employees', 0)} active, {m.get('on_leave_employees', 0)} on leave)\n"
                f"- **Pending Leave Requests**: {m.get('pending_leave_requests', 0)}\n"
                f"- **Average Tenure**: {m.get('average_tenure_months', 0)} months\n"
                f"- **Onboarding Completion**: {m.get('onboarding_completion_rate', 0)}%"
            )

        matches = data.get("matches", [])
        if matches:
            lines = [f"- **{m['title']}** ({m['category']}): {m['snippet']}" for m in matches]
            return "Based on our HR Policy Library:\n" + "\n".join(lines)

        return (
            "I'm here to help with leave balances, PTO requests, employee directory lookups, "
            "onboarding checklists, HR analytics, and company policies. Try asking about our remote work policy or your leave balance!"
        )
