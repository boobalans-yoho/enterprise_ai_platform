
from datetime import datetime, timezone
from uuid import uuid4


class ApprovalManager:
    """Manage human approval and rejection of agent actions."""

    def __init__(self):
        self.pending_actions = {}
        self.approval_history = []

    def request_approval(
        self,
        task: str,
        tool_name: str,
        tool_input: dict | None = None,
        reason: str = "This action requires human approval.",
    ) -> dict:

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty")

        if not isinstance(tool_name, str) or not tool_name.strip():
            raise ValueError("Tool name cannot be empty")

        action_id = str(uuid4())

        action = {
            "action_id": action_id,
            "task": task,
            "tool_name": tool_name,
            "tool_input": tool_input or {},
            "reason": reason,
            "status": "pending_approval",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        self.pending_actions[action_id] = action
        return action.copy()

    def approve(self, action_id: str) -> dict:
        action = self.pending_actions.pop(action_id, None)

        if action is None:
            raise KeyError("Pending approval action not found")

        action["status"] = "approved"
        action["reviewed_at"] = datetime.now(timezone.utc).isoformat()

        self.approval_history.append(action)
        return action.copy()

    def reject(self, action_id: str, reason: str = "") -> dict:
        action = self.pending_actions.pop(action_id, None)

        if action is None:
            raise KeyError("Pending approval action not found")

        action["status"] = "rejected"
        action["rejection_reason"] = reason
        action["reviewed_at"] = datetime.now(timezone.utc).isoformat()

        self.approval_history.append(action)
        return action.copy()

    def get_pending(self) -> list[dict]:
        return [item.copy() for item in self.pending_actions.values()]

    def get_history(self) -> list[dict]:
        return [item.copy() for item in self.approval_history]


Approval = ApprovalManager
