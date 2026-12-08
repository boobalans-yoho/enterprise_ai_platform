import json
import pytest

from app.agent.approval import ApprovalManager
from app.agent.audit import AgentAuditLogger
from app.agent.memory import AgentMemory
from app.agent.planner import AgentPlanner


# =========================
# APPROVAL MANAGER TESTS
# =========================

def test_request_approval_success():
    manager = ApprovalManager()

    result = manager.request_approval(
        task="Delete customer records",
        tool_name="delete_records",
        tool_input={"customer_id": 101},
    )

    assert result["task"] == "Delete customer records"
    assert result["tool_name"] == "delete_records"
    assert result["tool_input"] == {"customer_id": 101}
    assert result["status"] == "pending_approval"
    assert result["action_id"]
    assert result["created_at"]


def test_request_approval_default_values():
    manager = ApprovalManager()

    result = manager.request_approval(
        task="Send report",
        tool_name="send_email",
    )

    assert result["tool_input"] == {}
    assert result["reason"] == "This action requires human approval."


@pytest.mark.parametrize("task", ["", " ", None, 123])
def test_request_approval_invalid_task(task):
    manager = ApprovalManager()

    with pytest.raises(ValueError):
        manager.request_approval(task, "sample_tool")


@pytest.mark.parametrize("tool_name", ["", " ", None, 123])
def test_request_approval_invalid_tool_name(tool_name):
    manager = ApprovalManager()

    with pytest.raises(ValueError):
        manager.request_approval("Sample task", tool_name)


def test_get_pending_returns_pending_actions():
    manager = ApprovalManager()

    manager.request_approval("Task 1", "tool1")
    manager.request_approval("Task 2", "tool2")

    pending = manager.get_pending()

    assert len(pending) == 2
    assert all(item["status"] == "pending_approval" for item in pending)


def test_approve_action_success():
    manager = ApprovalManager()

    requested = manager.request_approval("Run task", "sample_tool")
    action_id = requested["action_id"]

    result = manager.approve(action_id)

    assert result["status"] == "approved"
    assert result["action_id"] == action_id
    assert "reviewed_at" in result
    assert action_id not in manager.pending_actions
    assert len(manager.get_history()) == 1


def test_approve_unknown_action():
    manager = ApprovalManager()

    with pytest.raises(KeyError):
        manager.approve("unknown-id")


def test_reject_action_success():
    manager = ApprovalManager()

    requested = manager.request_approval("Delete data", "delete_tool")

    result = manager.reject(
        requested["action_id"],
        reason="Not authorized",
    )

    assert result["status"] == "rejected"
    assert result["rejection_reason"] == "Not authorized"
    assert "reviewed_at" in result
    assert len(manager.get_pending()) == 0
    assert len(manager.get_history()) == 1


def test_reject_unknown_action():
    manager = ApprovalManager()

    with pytest.raises(KeyError):
        manager.reject("unknown-id")


def test_approval_history_contains_approved_and_rejected():
    manager = ApprovalManager()

    approved = manager.request_approval("Task 1", "tool1")
    rejected = manager.request_approval("Task 2", "tool2")

    manager.approve(approved["action_id"])
    manager.reject(rejected["action_id"], "Rejected by reviewer")

    history = manager.get_history()

    assert len(history) == 2
    assert history[0]["status"] == "approved"
    assert history[1]["status"] == "rejected"


# =========================
# AUDIT LOGGER TESTS
# =========================

def test_log_event_success():
    logger = AgentAuditLogger()

    event = logger.log_event(
        event_type="agent_started",
        details={"task": "Generate report"},
        actor="admin",
    )

    assert event["event_type"] == "agent_started"
    assert event["actor"] == "admin"
    assert event["details"]["task"] == "Generate report"
    assert event["event_id"]
    assert event["timestamp"]


def test_log_event_default_values():
    logger = AgentAuditLogger()

    event = logger.log_event("task_completed")

    assert event["actor"] == "agent"
    assert event["details"] == {}


@pytest.mark.parametrize("event_type", ["", " ", None, 123])
def test_log_event_invalid_event_type(event_type):
    logger = AgentAuditLogger()

    with pytest.raises(ValueError):
        logger.log_event(event_type)


def test_get_all_events():
    logger = AgentAuditLogger()

    logger.log_event("started")
    logger.log_event("completed")

    events = logger.get_events()

    assert len(events) == 2


def test_filter_events_by_type():
    logger = AgentAuditLogger()

    logger.log_event("started")
    logger.log_event("completed")
    logger.log_event("started")

    events = logger.get_events(event_type="started")

    assert len(events) == 2
    assert all(event["event_type"] == "started" for event in events)


def test_get_events_unknown_type():
    logger = AgentAuditLogger()

    logger.log_event("started")

    assert logger.get_events("unknown") == []


def test_clear_events():
    logger = AgentAuditLogger()

    logger.log_event("started")
    logger.clear_events()

    assert logger.get_events() == []


def test_audit_logger_writes_json_file(tmp_path):
    log_file = tmp_path / "logs" / "audit.jsonl"
    logger = AgentAuditLogger(str(log_file))

    logger.log_event(
        "customer_updated",
        details={"customer_id": 1001},
    )

    assert log_file.exists()

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1

    saved_event = json.loads(lines[0])

    assert saved_event["event_type"] == "customer_updated"
    assert saved_event["details"]["customer_id"] == 1001


def test_audit_logger_appends_multiple_events(tmp_path):
    log_file = tmp_path / "audit.jsonl"
    logger = AgentAuditLogger(str(log_file))

    logger.log_event("started")
    logger.log_event("completed")

    lines = log_file.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 2


# =========================
# AGENT MEMORY TESTS
# =========================

def test_memory_initialization():
    memory = AgentMemory()

    assert len(memory) == 0
    assert memory.get_all() == []


def test_memory_invalid_max_memories():
    with pytest.raises(ValueError):
        AgentMemory(0)


def test_add_memory_success():
    memory = AgentMemory()

    result = memory.add_memory(
        task="Calculate revenue",
        result={"revenue": 50000},
        metadata={"department": "sales"},
    )

    assert result["task"] == "Calculate revenue"
    assert result["result"] == {"revenue": 50000}
    assert result["metadata"]["department"] == "sales"
    assert result["memory_id"]
    assert result["created_at"]
    assert len(memory) == 1


@pytest.mark.parametrize("task", ["", " ", None, 123])
def test_add_memory_invalid_task(task):
    memory = AgentMemory()

    with pytest.raises(ValueError):
        memory.add_memory(task)


def test_add_memory_default_values():
    memory = AgentMemory()

    result = memory.add_memory("Simple task")

    assert result["result"] is None
    assert result["metadata"] == {}


def test_memory_max_limit_removes_oldest():
    memory = AgentMemory(max_memories=2)

    memory.add_memory("Task one")
    memory.add_memory("Task two")
    memory.add_memory("Task three")

    results = memory.get_all()

    assert len(results) == 2
    assert results[0]["task"] == "Task two"
    assert results[1]["task"] == "Task three"


def test_memory_search_by_task():
    memory = AgentMemory()

    memory.add_memory("Generate sales report")
    memory.add_memory("Update customer details")

    results = memory.search("sales")

    assert len(results) == 1
    assert results[0]["task"] == "Generate sales report"


def test_memory_search_by_result():
    memory = AgentMemory()

    memory.add_memory(
        "Calculate total",
        result={"revenue": 75000},
    )

    results = memory.search("75000")

    assert len(results) == 1


@pytest.mark.parametrize("keyword", ["", " ", None, 123])
def test_memory_search_invalid_keyword(keyword):
    memory = AgentMemory()

    with pytest.raises(ValueError):
        memory.search(keyword)


def test_memory_search_is_case_insensitive():
    memory = AgentMemory()

    memory.add_memory("Generate SALES report")

    assert len(memory.search("sales")) == 1


def test_get_latest_memories():
    memory = AgentMemory()

    memory.add_memory("First")
    memory.add_memory("Second")
    memory.add_memory("Third")

    latest = memory.get_latest(2)

    assert len(latest) == 2
    assert latest[0]["task"] == "Third"
    assert latest[1]["task"] == "Second"


def test_get_latest_default_limit():
    memory = AgentMemory()

    for number in range(7):
        memory.add_memory(f"Task {number}")

    assert len(memory.get_latest()) == 5


@pytest.mark.parametrize("limit", [0, -1])
def test_get_latest_invalid_limit(limit):
    memory = AgentMemory()

    with pytest.raises(ValueError):
        memory.get_latest(limit)


def test_clear_memory():
    memory = AgentMemory()

    memory.add_memory("Task one")
    memory.clear()

    assert len(memory) == 0
    assert memory.get_all() == []


# =========================
# AGENT PLANNER TESTS
# =========================

def test_planner_sales_tool():
    planner = AgentPlanner()

    result = planner.plan("Generate monthly sales report")

    assert result["status"] == "planned"
    assert result["selected_tool"] == "sales"


def test_planner_knowledge_tool():
    planner = AgentPlanner()

    result = planner.plan("Search company policy document")

    assert result["selected_tool"] == "knowledge"


def test_planner_crm_tool():
    planner = AgentPlanner()

    result = planner.plan("Update customer details")

    assert result["selected_tool"] == "crm"


def test_planner_email_tool():
    planner = AgentPlanner()

    result = planner.plan("Draft an email to the customer")

    assert result["selected_tool"] == "email"


def test_planner_prediction_tool():
    planner = AgentPlanner()

    result = planner.plan("Predict customer churn")

    assert result["selected_tool"] == "prediction"


def test_planner_external_api_tool():
    planner = AgentPlanner()

    result = planner.plan("Get live weather data")

    assert result["selected_tool"] == "external_api"


def test_planner_unknown_task_needs_clarification():
    planner = AgentPlanner()

    result = planner.plan("Tell me a random joke")

    assert result["status"] == "needs_clarification"
    assert result["selected_tool"] is None
    assert result["reason"] == "No matching tool was identified."


@pytest.mark.parametrize("task", ["", " ", None, 123])
def test_planner_invalid_task(task):
    planner = AgentPlanner()

    with pytest.raises(ValueError):
        planner.plan(task)


def test_planner_uses_custom_tool_description():
    planner = AgentPlanner(
        tool_descriptions={
            "sales": "Fetch sales data from database."
        }
    )

    result = planner.plan("Show sales report")

    assert result["description"] == "Fetch sales data from database."


def test_planner_default_tool_description():
    planner = AgentPlanner()

    result = planner.plan("Show sales report")

    assert result["description"] == "Execute the selected operation."


def test_planner_first_matching_rule_wins():
    planner = AgentPlanner()

    result = planner.plan("Generate sales report and send email")

    assert result["selected_tool"] == "sales"
