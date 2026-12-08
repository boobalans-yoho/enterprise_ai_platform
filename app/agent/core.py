
import json
from uuid import uuid4
from typing import Any, Callable

from app.guards import (
    InputGuard,
    OutputGuard,
    BudgetGuard,
    PIIGuard,
)


class AIAgent:
    """Enterprise AI Agent with safety guards and human approval."""

    def __init__(
        self,
        tools: dict[str, Callable] | None = None,
        approval_required_tools: set[str] | None = None,
        input_guard=None,
        output_guard=None,
        pii_guard=None,
        budget_guard=None,
    ):
        self.tools = tools or {}
        self.approval_required_tools = approval_required_tools or set()

        self.input_guard = input_guard or InputGuard()
        self.output_guard = output_guard or OutputGuard()
        self.pii_guard = pii_guard or PIIGuard()
        self.budget_guard = budget_guard or BudgetGuard()

        self.pending_actions = {}
        self.history = []

    def register_tool(
        self,
        name: str,
        function: Callable,
        requires_approval: bool = False,
    ):
        if not name or not callable(function):
            raise ValueError("Valid tool name and function are required")

        self.tools[name] = function

        if requires_approval:
            self.approval_required_tools.add(name)

    def _sanitize(self, value):
        """Redact sensitive information recursively."""

        if isinstance(value, str):
            pii_result = self.pii_guard.redact(value)
            output_result = self.output_guard.check(
                pii_result["redacted_text"]
            )
            return output_result["output"]

        if isinstance(value, dict):
            return {
                key: self._sanitize(item)
                for key, item in value.items()
            }

        if isinstance(value, list):
            return [self._sanitize(item) for item in value]

        if isinstance(value, tuple):
            return tuple(self._sanitize(item) for item in value)

        return value

    def _check_input(self, task: str, payload: dict) -> dict:
        combined_input = task + " " + json.dumps(
            payload,
            default=str,
            ensure_ascii=False,
        )

        return self.input_guard.check(combined_input)

    def run(
        self,
        task: str,
        tool_name: str | None = None,
        tool_input: dict[str, Any] | None = None,
        approved: bool = False,
    ) -> dict:

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty")

        if tool_name is None:
            return {
                "status": "needs_tool_selection",
                "task": task,
                "message": "Select a registered tool.",
            }

        if tool_name not in self.tools:
            raise ValueError(f"Unknown tool: {tool_name}")

        payload = tool_input or {}

        if not isinstance(payload, dict):
            raise ValueError("Tool input must be a dictionary")

        input_result = self._check_input(task, payload)

        if not input_result["allowed"]:
            return {
                "status": "blocked",
                "reason": input_result["reason"],
                "risk": input_result["risk"],
            }

        if (
            tool_name in self.approval_required_tools
            and not approved
        ):
            action_id = str(uuid4())

            self.pending_actions[action_id] = {
                "action_id": action_id,
                "task": task,
                "tool_name": tool_name,
                "tool_input": payload,
                "status": "pending_approval",
            }

            return {
                "status": "pending_approval",
                "action_id": action_id,
                "task": task,
                "tool_name": tool_name,
                "message": "Human approval is required.",
            }

        return self._execute(task, tool_name, payload)

    def _execute(
        self,
        task: str,
        tool_name: str,
        payload: dict,
    ) -> dict:

        token_estimate = max(
            1,
            (
                len(task)
                + len(json.dumps(payload, default=str))
            ) // 4,
        )

        budget_result = self.budget_guard.check(token_estimate)

        if not budget_result["allowed"]:
            return {
                "status": "blocked",
                "reason": budget_result["reason"],
                "budget": budget_result,
            }

        self.budget_guard.record_usage(token_estimate)

        try:
            result = self.tools[tool_name](**payload)
            safe_result = self._sanitize(result)

            record = {
                "run_id": str(uuid4()),
                "task": task,
                "tool_name": tool_name,
                "status": "completed",
                "result": safe_result,
                "estimated_tokens": token_estimate,
            }

        except Exception as exc:
            record = {
                "run_id": str(uuid4()),
                "task": task,
                "tool_name": tool_name,
                "status": "failed",
                "error": str(exc),
            }

        self.history.append(record)
        return record

    def approve(self, action_id: str) -> dict:
        if action_id not in self.pending_actions:
            raise KeyError("Pending action not found")

        action = self.pending_actions.pop(action_id)

        result = self._execute(
            task=action["task"],
            tool_name=action["tool_name"],
            payload=action["tool_input"],
        )

        result["approval_status"] = "approved"
        return result

    def reject(self, action_id: str) -> dict:
        if action_id not in self.pending_actions:
            raise KeyError("Pending action not found")

        action = self.pending_actions.pop(action_id)

        return {
            "action_id": action_id,
            "task": action["task"],
            "status": "rejected",
        }

    def get_history(self) -> list[dict]:
        return self.history.copy()

    def get_pending_actions(self) -> list[dict]:
        return list(self.pending_actions.values())


Agent = AIAgent
