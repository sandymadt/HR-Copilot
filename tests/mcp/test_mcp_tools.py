"""Phase 6 tests: All 15 MCP tools called directly + InProcessMCPClient schema checks."""

import sys
from datetime import date
from pathlib import Path

MCP_DIR = Path(__file__).resolve().parents[2] / "mcp-server"
if str(MCP_DIR) not in sys.path:
    sys.path.insert(0, str(MCP_DIR))

from server import create_mcp_server  # noqa: E402
from tools.employee_tools import (  # noqa: E402
    create_employee_tool,
    get_department_employees_tool,
    get_employee_count_tool,
    get_employee_tool,
    search_employees_tool,
    update_employee_tool,
)
from tools.hr_tools import (  # noqa: E402
    generate_hr_report_tool,
    get_onboarding_checklist_tool,
    search_hr_policies_tool,
)
from tools.leave_tools import (  # noqa: E402
    apply_leave_tool,
    approve_leave_tool,
    get_leave_balance_tool,
    get_leave_history_tool,
    get_pending_leaves_tool,
    reject_leave_tool,
)

from app.agents.mcp_client import InProcessMCPClient  # noqa: E402
from app.models.department import Department  # noqa: E402
from app.models.employee import Employee  # noqa: E402
from app.models.leave import LeaveBalance  # noqa: E402
from app.models.user import User  # noqa: E402
from app.security.password import hash_password  # noqa: E402


def test_inprocess_mcp_client_returns_15_valid_json_schemas() -> None:
    defs = InProcessMCPClient().get_tool_definitions()
    assert len(defs) == 15
    names = [d["name"] for d in defs]
    assert len(set(names)) == 15
    for tool_def in defs:
        assert isinstance(tool_def["name"], str) and tool_def["name"]
        assert isinstance(tool_def["description"], str) and tool_def["description"]
        params = tool_def["parameters"]
        assert params["type"] == "object"
        assert "properties" in params
        assert "required" in params

    mcp = create_mcp_server()
    assert mcp.name == "hr-copilot-mcp"


async def test_all_15_mcp_tools_execute_against_db(db_session) -> None:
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
        joining_date=date(2023, 1, 10),
    )
    db_session.add(hr_emp)
    await db_session.flush()
    db_session.add(LeaveBalance(employee_id=hr_emp.id))
    await db_session.commit()

    # 3. create_employee
    created = await create_employee_tool(
        db_session,
        emp_id="EMP001",
        full_name="Alex Rivera",
        email="alex@acme.dev",
        department_id=str(dept.id),
        joining_date="2026-03-01",
        designation="Backend Engineer",
    )
    assert created.emp_id == "EMP001"

    # 1. get_employee
    fetched = await get_employee_tool(db_session, "EMP001")
    assert fetched.full_name == "Alex Rivera"

    # 2. search_employees
    searched = await search_employees_tool(db_session, department="Engineering")
    assert searched.total == 2

    # 4. update_employee
    updated = await update_employee_tool(
        db_session, "EMP001", {"designation": "Senior Backend Engineer"}
    )
    assert updated.designation == "Senior Backend Engineer"

    # 5. get_department_employees
    dept_emps = await get_department_employees_tool(db_session, "Engineering")
    assert dept_emps.total == 2

    # 6. get_employee_count
    count = await get_employee_count_tool(db_session, department="Engineering")
    assert count == 2

    # 7. apply_leave
    leave1 = await apply_leave_tool(
        db_session,
        employee_id="EMP001",
        leave_type="CASUAL",
        start_date="2026-04-01",
        end_date="2026-04-02",
        reason="Personal",
    )
    assert leave1.days == 2

    leave2 = await apply_leave_tool(
        db_session,
        employee_id="EMP001",
        leave_type="SICK",
        start_date="2026-05-01",
        end_date="2026-05-01",
        reason="Checkup",
    )

    # 8. get_leave_balance
    bal = await get_leave_balance_tool(db_session, "EMP001")
    assert bal.casual_remaining == 12

    # 12. get_pending_leaves
    pending = await get_pending_leaves_tool(db_session)
    assert len(pending) == 2

    # 10. approve_leave
    approved = await approve_leave_tool(
        db_session, leave_id=str(leave1.id), approver_id="EMP002"
    )
    assert approved.status == "APPROVED"

    # 11. reject_leave
    rejected = await reject_leave_tool(
        db_session, leave_id=str(leave2.id), approver_id="EMP002", note="Reschedule"
    )
    assert rejected.status == "REJECTED"

    # 9. get_leave_history
    history = await get_leave_history_tool(db_session, "EMP001", limit=10)
    assert len(history) == 2

    # 13. search_hr_policies (empty KB -> [])
    policies = await search_hr_policies_tool(db_session, query="leave policy", top_k=3)
    assert policies == []

    # 14. get_onboarding_checklist
    checklist = await get_onboarding_checklist_tool(db_session, "EMP001")
    assert checklist.total == 4
    assert checklist.completed == 0
    assert checklist.completion_pct == 0.0

    # 15. generate_hr_report
    report = await generate_hr_report_tool(db_session, period="2026-03")
    assert report.total_employees == 2
    assert report.top_joining_dept == "Engineering"
