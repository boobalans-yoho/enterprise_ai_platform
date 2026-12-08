import pytest
from unittest.mock import MagicMock

from app.agent.core import AIAgent, Agent


def make_agent(
    tools=None,
    approval_required_tools=None,
    input_allowed=True,
    budget_allowed=True,
):
    input_guard = MagicMock()
    input_guard.check.return_value = {
        "allowed": input_allowed,
        "reason": "Unsafe input",
        "risk": "high",
    }

    output_guard = MagicMock()
    output_guard.check.side_effect = lambda value: {"output": value}

    pii_guard = MagicMock()
    pii_guard.redact.side_effect = lambda value: {"redacted_text": value}

    budget_guard = MagicMock()
    budget_guard.check.return_value = {
        "allowed": budget_allowed,
        "reason": "Budget exceeded",
    }

    agent = AIAgent(
        tools=tools,
        approval_required_tools=approval_required_tools,
        input_guard=input_guard,
        output_guard=output_guard,
        pii_guard=pii_guard,
        budget_guard=budget_guard,
    )

    return agent


def test_agent_alias():
    assert Agent is AIAgent


def test_agent_initialization():
    agent = make_agent()

    assert agent.tools == {}
    assert agent.approval_required_tools == set()
    assert agent.pending_actions == {}
    assert agent.history == []


def test_agent_initialization_with_tools():
    tool = lambda: "ok"
    agent = make_agent(tools={"sample": tool})

    assert agent.tools["sample"] is tool


def test_register_tool_success():
    agent = make_agent()
    tool = lambda: "success"

    agent.register_tool("sample", tool)

    assert agent.tools["sample"] is tool
    assert "sample" not in agent.approval_required_tools


def test_register_tool_requires_approval():
    agent = make_agent()

    agent.register_tool("delete", lambda: "deleted", requires_approval=True)

    assert "delete" in agent.approval_required_tools


@pytest.mark.parametrize(
    "name,function",
    [
        ("", lambda: None),
        (None, lambda: None),
        ("invalid", None),
        ("invalid", "not callable"),
    ],
)
def test_register_tool_invalid(name, function):
    agent = make_agent()

    with pytest.raises(ValueError, match="Valid tool name and function are required"):
        agent.register_tool(name, function)


def test_sanitize_string():
    agent = make_agent()

    result = agent._sanitize("hello")

    assert result == "hello"
    agent.pii_guard.redact.assert_called_once_with("hello")
    agent.output_guard.check.assert_called_once_with("hello")


def test_sanitize_dictionary():
    agent = make_agent()

    result = agent._sanitize({"name": "Alice", "city": "Chennai"})

    assert result == {"name": "Alice", "city": "Chennai"}


def test_sanitize_list():
    agent = make_agent()

    result = agent._sanitize(["one", "two"])

    assert result == ["one", "two"]


def test_sanitize_tuple():
    agent = make_agent()

    result = agent._sanitize(("one", "two"))

    assert result == ("one", "two")


def test_sanitize_non_string_value():
    agent = make_agent()

    assert agent._sanitize(123) == 123
    assert agent._sanitize(None) is None
    assert agent._sanitize(True) is True


def test_sanitize_nested_structure():
    agent = make_agent()

    data = {
        "items": ["hello", {"message": "world"}],
        "values": ("one", "two"),
        "count": 5,
    }

    result = agent._sanitize(data)

    assert result == data


def test_check_input_calls_input_guard():
    agent = make_agent()

    result = agent._check_input("test task", {"value": 10})

    assert result["allowed"] is True
    agent.input_guard.check.assert_called_once()
    combined = agent.input_guard.check.call_args[0][0]
    assert "test task" in combined
    assert '"value": 10' in combined


def test_run_empty_task():
    agent = make_agent()

    with pytest.raises(ValueError, match="Task cannot be empty"):
        agent.run("")

    with pytest.raises(ValueError, match="Task cannot be empty"):
        agent.run("   ")

    with pytest.raises(ValueError, match="Task cannot be empty"):
        agent.run(None)


def test_run_without_tool_selection():
    agent = make_agent()

    result = agent.run("Calculate something")

    assert result == {
        "status": "needs_tool_selection",
        "task": "Calculate something",
        "message": "Select a registered tool.",
    }


def test_run_unknown_tool():
    agent = make_agent()

    with pytest.raises(ValueError, match="Unknown tool: missing"):
        agent.run("test", tool_name="missing")


def test_run_invalid_tool_input():
    agent = make_agent(tools={"sample": lambda: "ok"})

    with pytest.raises(ValueError, match="Tool input must be a dictionary"):
        agent.run("test", tool_name="sample", tool_input="invalid")


def test_run_blocked_input():
    agent = make_agent(
        tools={"sample": lambda: "ok"},
        input_allowed=False,
    )

    result = agent.run("unsafe task", tool_name="sample")

    assert result == {
        "status": "blocked",
        "reason": "Unsafe input",
        "risk": "high",
    }
    assert agent.history == []


def test_run_success():
    agent = make_agent(
        tools={"add": lambda a, b: {"result": a + b}},
    )

    result = agent.run(
        "Add two numbers",
        tool_name="add",
        tool_input={"a": 10, "b": 20},
    )

    assert result["status"] == "completed"
    assert result["result"] == {"result": 30}
    assert result["tool_name"] == "add"
    assert result["estimated_tokens"] >= 1
    assert result["run_id"]
    assert len(agent.history) == 1
    agent.budget_guard.record_usage.assert_called_once()


def test_run_with_empty_tool_input():
    agent = make_agent(tools={"sample": lambda: "ok"})

    result = agent.run("test", tool_name="sample", tool_input={})

    assert result["status"] == "completed"
    assert result["result"] == "ok"


def test_run_approved_bypasses_pending_approval():
    agent = make_agent(
        tools={"delete": lambda: "deleted"},
        approval_required_tools={"delete"},
    )

    result = agent.run(
        "Delete record",
        tool_name="delete",
        approved=True,
    )

    assert result["status"] == "completed"
    assert result["result"] == "deleted"
    assert agent.pending_actions == {}


def test_run_requires_human_approval():
    agent = make_agent(
        tools={"delete": lambda: "deleted"},
        approval_required_tools={"delete"},
    )

    result = agent.run("Delete record", tool_name="delete")

    assert result["status"] == "pending_approval"
    assert result["action_id"]
    assert result["tool_name"] == "delete"
    assert result["task"] == "Delete record"
    assert result["action_id"] in agent.pending_actions
    assert result["message"] == "Human approval is required."


def test_run_budget_blocked():
    agent = make_agent(
        tools={"sample": lambda: "ok"},
        budget_allowed=False,
    )

    result = agent.run("test task", tool_name="sample")

    assert result["status"] == "blocked"
    assert result["reason"] == "Budget exceeded"
    assert result["budget"]["allowed"] is False
    agent.budget_guard.record_usage.assert_not_called()
    assert agent.history == []


def test_run_tool_exception():
    def broken_tool():
        raise RuntimeError("Tool failed")

    agent = make_agent(tools={"broken": broken_tool})

    result = agent.run("Run broken tool", tool_name="broken")

    assert result["status"] == "failed"
    assert result["error"] == "Tool failed"
    assert result["run_id"]
    assert len(agent.history) == 1


def test_approve_pending_action():
    agent = make_agent(
        tools={"delete": lambda: "deleted"},
        approval_required_tools={"delete"},
    )

    pending = agent.run("Delete record", tool_name="delete")
    result = agent.approve(pending["action_id"])

    assert result["status"] == "completed"
    assert result["approval_status"] == "approved"
    assert result["result"] == "deleted"
    assert pending["action_id"] not in agent.pending_actions


def test_approve_unknown_action():
    agent = make_agent()

    with pytest.raises(KeyError, match="Pending action not found"):
        agent.approve("unknown-id")


def test_reject_pending_action():
    agent = make_agent(
        tools={"delete": lambda: "deleted"},
        approval_required_tools={"delete"},
    )

    pending = agent.run("Delete record", tool_name="delete")
    result = agent.reject(pending["action_id"])

    assert result == {
        "action_id": pending["action_id"],
        "task": "Delete record",
        "status": "rejected",
    }
    assert pending["action_id"] not in agent.pending_actions
    assert agent.history == []


def test_reject_unknown_action():
    agent = make_agent()

    with pytest.raises(KeyError, match="Pending action not found"):
        agent.reject("unknown-id")


def test_get_history_returns_copy():
    agent = make_agent(tools={"sample": lambda: "ok"})
    agent.run("test", tool_name="sample")

    history = agent.get_history()

    assert len(history) == 1
    history.clear()
    assert len(agent.history) == 1


def test_get_pending_actions():
    agent = make_agent(
        tools={"delete": lambda: "deleted"},
        approval_required_tools={"delete"},
    )

    agent.run("Delete record", tool_name="delete")

    pending = agent.get_pending_actions()

    assert len(pending) == 1
    assert pending[0]["status"] == "pending_approval"


def test_get_pending_actions_returns_list():
    agent = make_agent()

    result = agent.get_pending_actions()

    assert isinstance(result, list)
    assert result == []


def test_execute_sanitizes_nested_tool_result():
    agent = make_agent(
        tools={
            "sample": lambda: {
                "message": "hello",
                "items": ["one", "two"],
            }
        }
    )

    result = agent.run("test", tool_name="sample")

    assert result["status"] == "completed"
    assert result["result"] == {
        "message": "hello",
        "items": ["one", "two"],
    }
