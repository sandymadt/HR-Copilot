"""Integration test for HRCopilotAgent end-to-end conversation persistence."""

import pytest

from app.agents.agent import HRCopilotAgent
from app.models.chat_session import ChatMessage
from sqlalchemy import select


@pytest.mark.asyncio
async def test_agent_persists_chat_history(db_session, seeded_data) -> None:
    agent = HRCopilotAgent(db_session)
    user = seeded_data["employee_user"]

    res1 = await agent.handle_message(user=user, message="What is my leave balance?")
    assert res1.intent == "leave_balance"
    assert "18.0" in res1.reply

    res2 = await agent.handle_message(
        user=user,
        message="Show headcount analytics",
        session_id=res1.session_id,
    )
    assert res2.session_id == res1.session_id

    msgs = list(
        db_session.scalars(
            select(ChatMessage).where(ChatMessage.session_id == res1.session_id)
        ).all()
    )
    assert len(msgs) == 4
