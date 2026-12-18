"""Unit tests for the AI IntentParser."""

from app.agents.intent_parser import IntentParser


def test_intent_parser_classifications() -> None:
    parser = IntentParser()

    assert parser.parse("What is my leave balance?").intent == "leave_balance"
    apply_res = parser.parse("Apply for annual leave from 2026-12-21 to 2026-12-23")
    assert apply_res.intent == "apply_leave"
    assert apply_res.entities["dates"] == ["2026-12-21", "2026-12-23"]
    assert parser.parse("Show headcount analytics").intent == "analytics_summary"
    assert parser.parse("Find employee Priya Nair").intent == "employee_lookup"
    assert parser.parse("Tell me about the parental leave policy").intent == "policy_qa"
