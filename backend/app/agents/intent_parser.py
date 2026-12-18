"""Rule-based + keyword intent parser for HR Copilot queries."""

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParsedIntent:
    intent: str
    entities: dict[str, Any] = field(default_factory=dict)


class IntentParser:
    """Classifies user HR utterances and extracts structured parameters."""

    DATE_PATTERN = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")

    def parse(self, message: str) -> ParsedIntent:
        text = message.strip()
        lower = text.lower()
        entities: dict[str, Any] = {}

        dates = self.DATE_PATTERN.findall(text)
        if dates:
            entities["dates"] = dates

        # Leave balance / PTO inquiry
        if any(kw in lower for kw in ["leave balance", "pto balance", "remaining days", "how many leave", "days left"]):
            return ParsedIntent(intent="leave_balance", entities=entities)

        # Apply for leave
        if any(kw in lower for kw in ["apply for leave", "request leave", "book leave", "take leave", "time off from"]):
            for ltype in ("annual", "sick", "parental", "unpaid"):
                if ltype in lower:
                    entities["leave_type"] = ltype
                    break
            else:
                entities["leave_type"] = "annual"
            return ParsedIntent(intent="apply_leave", entities=entities)

        # Leave requests / pending approvals
        if any(kw in lower for kw in ["leave request", "pending leave", "my leaves", "leave status", "who is on leave"]):
            return ParsedIntent(intent="leave_status", entities=entities)

        # Onboarding checklist
        if any(kw in lower for kw in ["onboarding", "new hire checklist", "checklist", "tasks for"]):
            return ParsedIntent(intent="onboarding_status", entities=entities)

        # Analytics / headcount
        if any(kw in lower for kw in ["headcount", "analytics", "department breakdown", "how many employees", "workforce", "turnover", "metrics"]):
            return ParsedIntent(intent="analytics_summary", entities=entities)

        # Employee lookup
        if any(kw in lower for kw in ["find employee", "who is", "lookup", "directory", "email of", "contact for", "employees in"]):
            cleaned = re.sub(
                r"(find employee|who is|lookup|email of|contact for|employees in|search for)",
                "",
                lower,
            ).strip(" ?.")
            entities["query"] = cleaned or text
            return ParsedIntent(intent="employee_lookup", entities=entities)

        # Policy / handbook Q&A
        if any(
            kw in lower
            for kw in [
                "policy",
                "handbook",
                "remote work",
                "wfh",
                "work from home",
                "parental",
                "benefits",
                "reimbursement",
                "expense",
                "travel",
                "holiday",
                "carryover",
                "dress code",
                "notice period",
            ]
        ):
            entities["query"] = text
            return ParsedIntent(intent="policy_qa", entities=entities)

        # Default fallback searches policies & provides HR guidance
        entities["query"] = text
        return ParsedIntent(intent="general_hr", entities=entities)
