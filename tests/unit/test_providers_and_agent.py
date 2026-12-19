"""Phase 7 unit tests: LLM providers, tool-call normalization, HRAgent loop, and AI routes."""

from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from anthropic import RateLimitError as AnthropicRateLimitError
from openai import RateLimitError as OpenAIRateLimitError

from app.agents.agent import MAX_ITERATIONS, HRAgent
from app.models.department import Department
from app.models.employee import Employee
from app.models.leave import LeaveBalance, LeaveRequest
from app.models.user import User
from app.providers import AnthropicProvider, OpenAIProvider, get_provider
from app.providers.base import LLMProvider, LLMResponse, ToolCall
from app.security.jwt import create_access_token
from app.security.password import hash_password
from app.utils.exceptions import AppException


class ScriptedProvider(LLMProvider):
    """Deterministic fake provider replaying scripted LLMResponses."""

    def __init__(self, responses: list[LLMResponse]) -> None:
        self._responses = list(responses)
        self.calls = 0

    async def chat(self, *, system_prompt, messages, tools) -> LLMResponse:
        self.calls += 1
        if not self._responses:
            return LLMResponse(text="Done", tool_calls=[])
        return self._responses.pop(0)


def test_get_provider_selection_and_missing_keys(monkeypatch) -> None:
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        get_provider()

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    get_settings.cache_clear()
    assert isinstance(get_provider(), OpenAIProvider)

    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        get_provider()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-123")
    get_settings.cache_clear()
    assert isinstance(get_provider(), AnthropicProvider)
    get_settings.cache_clear()


async def test_openai_provider_tool_normalization_and_rate_limit() -> None:
    provider = OpenAIProvider(api_key="sk-test", model="gpt-4o-mini")
    fake_msg = SimpleNamespace(
        content="",
        tool_calls=[
            SimpleNamespace(
                id="call_1",
                function=SimpleNamespace(
                    name="get_employee_count",
                    arguments='{"department": "Engineering"}',
                ),
            )
        ],
    )
    fake_resp = SimpleNamespace(choices=[SimpleNamespace(message=fake_msg)])

    with patch.object(
        provider.client.chat.completions, "create", new=AsyncMock(return_value=fake_resp)
    ):
        res = await provider.chat(
            system_prompt="sys",
            messages=[{"role": "user", "content": "count"}],
            tools=[{"name": "get_employee_count", "description": "d", "parameters": {}}],
        )
        assert len(res.tool_calls) == 1
        assert res.tool_calls[0].name == "get_employee_count"
        assert res.tool_calls[0].arguments == {"department": "Engineering"}

    req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    resp = httpx.Response(429, request=req)
    with patch.object(
        provider.client.chat.completions,
        "create",
        new=AsyncMock(side_effect=OpenAIRateLimitError("429", response=resp, body=None)),
    ):
        with pytest.raises(AppException) as exc_info:
            await provider.chat(system_prompt="sys", messages=[], tools=[])
        assert exc_info.value.status_code == 429


async def test_anthropic_provider_tool_normalization_and_rate_limit() -> None:
    provider = AnthropicProvider(api_key="sk-ant", model="claude-3-5-sonnet-20241022")
    fake_resp = SimpleNamespace(
        content=[
            SimpleNamespace(type="text", text="Checking balance..."),
            SimpleNamespace(
                type="tool_use",
                id="toolu_1",
                name="get_leave_balance",
                input={"employee_id": "EMP001"},
            ),
        ]
    )

    with patch.object(provider.client.messages, "create", new=AsyncMock(return_value=fake_resp)):
        res = await provider.chat(
            system_prompt="sys",
            messages=[{"role": "user", "content": "balance"}],
            tools=[{"name": "get_leave_balance", "description": "d", "parameters": {}}],
        )
        assert res.text == "Checking balance..."
        assert len(res.tool_calls) == 1
        assert res.tool_calls[0].name == "get_leave_balance"
        assert res.tool_calls[0].arguments == {"employee_id": "EMP001"}

    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    resp = httpx.Response(429, request=req)
    with patch.object(
        provider.client.messages,
        "create",
        new=AsyncMock(side_effect=AnthropicRateLimitError("429", response=resp, body=None)),
    ):
        with pytest.raises(AppException) as exc_info:
            await provider.chat(system_prompt="sys", messages=[], tools=[])
        assert exc_info.value.status_code == 429


async def _seed_hr_and_leave(db_session):
    dept = Department(name="Engineering", description="Eng")
    db_session.add(dept)
    await db_session.flush()

    hr_user = User(
        email="hr@acme.dev",
        hashed_password=hash_password("Secret123!"),
        role="HR_MANAGER",
    )
    db_session.add(hr_user)
    await db_session.flush()

    hr_emp = Employee(
        emp_id="EMP002",
        user_id=hr_user.id,
        full_name="Jordan HR",
        email="hr@acme.dev",
        department_id=dept.id,
        designation="HR Manager",
        joining_date=date(2023, 1, 1),
    )
    worker = Employee(
        emp_id="EMP001",
        full_name="Alex Dev",
        email="alex@acme.dev",
        department_id=dept.id,
        designation="Engineer",
        joining_date=date(2024, 1, 1),
    )
    db_session.add_all([hr_emp, worker])
    await db_session.flush()
    db_session.add_all([LeaveBalance(employee_id=hr_emp.id), LeaveBalance(employee_id=worker.id)])

    leave = LeaveRequest(
        employee_id=worker.id,
        leave_type="CASUAL",
        start_date=date(2026, 6, 1),
        end_date=date(2026, 6, 2),
        days=2,
        status="PENDING",
    )
    db_session.add(leave)
    await db_session.commit()
    return hr_user, leave


async def test_agent_text_only_tool_dedupe_and_iteration_cap(db_session) -> None:
    user = User(email="u@acme.dev", hashed_password=hash_password("Secret123!"), role="ADMIN")
    db_session.add(user)
    await db_session.commit()

    # 1. Text-only
    agent1 = HRAgent(db_session, ScriptedProvider([LLMResponse(text="Hello HR!", tool_calls=[])]))
    r1 = await agent1.respond(user=user, message="Hi")
    assert r1.response == "Hello HR!"
    assert r1.needs_confirmation is False

    # 2. Tool-then-answer with duplicate call in same batch
    dup_provider = ScriptedProvider(
        [
            LLMResponse(
                text="",
                tool_calls=[
                    ToolCall(id="1", name="get_employee_count", arguments={}),
                    ToolCall(id="2", name="get_employee_count", arguments={}),
                ],
            ),
            LLMResponse(text="There are 0 employees.", tool_calls=[]),
        ]
    )
    agent2 = HRAgent(db_session, dup_provider)
    r2 = await agent2.respond(user=user, message="Count?")
    assert len(r2.tool_results) == 1
    assert r2.response == "There are 0 employees."

    # 3. Iteration cap stops at MAX_ITERATIONS
    loop_provider = ScriptedProvider(
        [
            LLMResponse(
                text="",
                tool_calls=[ToolCall(id=f"c{i}", name="get_employee_count", arguments={"d": i})],
            )
            for i in range(10)
        ]
    )
    agent3 = HRAgent(db_session, loop_provider)
    r3 = await agent3.respond(user=user, message="Loop")
    assert loop_provider.calls == MAX_ITERATIONS
    assert "maximum tool-calling steps" in r3.response.lower()


async def test_agent_sensitive_confirmation_gate_roundtrip(db_session) -> None:
    hr_user, leave = await _seed_hr_and_leave(db_session)

    # First turn: LLM requests sensitive approve_leave -> agent MUST pause without executing
    provider_step1 = ScriptedProvider(
        [
            LLMResponse(
                text="",
                tool_calls=[
                    ToolCall(
                        id="call_approve",
                        name="approve_leave",
                        arguments={"leave_id": str(leave.id), "approver_id": "EMP002"},
                    )
                ],
            )
        ]
    )
    agent = HRAgent(db_session, provider_step1)
    paused = await agent.respond(user=hr_user, message="Approve that leave")
    assert paused.needs_confirmation is True
    assert paused.tool_results == []
    assert paused.pending_actions[0]["name"] == "approve_leave"

    # Confirm DB state NOT mutated yet
    await db_session.refresh(leave)
    assert leave.status == "PENDING"

    # Second turn: client sends confirmed=True -> executes once & returns final answer
    provider_step2 = ScriptedProvider(
        [LLMResponse(text="Leave request approved successfully.", tool_calls=[])]
    )
    agent_confirm = HRAgent(db_session, provider_step2)
    confirmed_resp = await agent_confirm.respond(
        user=hr_user,
        message="Confirm",
        session_id=paused.session_id,
        confirmed=True,
    )
    assert confirmed_resp.needs_confirmation is False
    assert len(confirmed_resp.tool_results) == 1
    assert confirmed_resp.tool_results[0]["success"] is True
    assert confirmed_resp.response == "Leave request approved successfully."

    await db_session.refresh(leave)
    assert leave.status == "APPROVED"


async def test_ai_chat_and_ask_policy_routes(async_client, db_session) -> None:
    hr_user, _ = await _seed_hr_and_leave(db_session)
    headers = {"Authorization": f"Bearer {create_access_token(str(hr_user.id), hr_user.role)}"}

    fake_provider = ScriptedProvider(
        [
            LLMResponse(
                text="",
                tool_calls=[ToolCall(id="c1", name="get_employee_count", arguments={})],
            ),
            LLMResponse(text="We have 2 employees.", tool_calls=[]),
        ]
    )
    with patch("app.api.routes.ai.get_provider", return_value=fake_provider):
        resp = await async_client.post(
            "/api/ai/chat",
            headers=headers,
            json={"message": "How many employees do we have?"},
        )
    assert resp.status_code == 200
    assert resp.json()["response"] == "We have 2 employees."

    # Empty policy KB returns explicit unavailable answer
    pol_resp = await async_client.post(
        "/api/ai/ask-policy",
        headers=headers,
        json={"question": "What is the parental leave policy?"},
    )
    assert pol_resp.status_code == 200
    assert pol_resp.json()["in_knowledge_base"] is False
    assert pol_resp.json()["sources"] == []
