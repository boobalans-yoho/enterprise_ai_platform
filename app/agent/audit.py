
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


class AgentAuditLogger:
    """Record agent activities for auditing."""

    def __init__(self, log_file: str | None = None):
        self.log_file = Path(log_file) if log_file else None
        self.events = []

        if self.log_file:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def log_event(
        self,
        event_type: str,
        details: dict | None = None,
        actor: str = "agent",
    ) -> dict:

        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("Event type cannot be empty")

        event = {
            "event_id": str(uuid4()),
            "event_type": event_type,
            "actor": actor,
            "details": details or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        self.events.append(event)

        if self.log_file:
            with self.log_file.open("a", encoding="utf-8") as file:
                file.write(json.dumps(event, ensure_ascii=False) + "\n")

        return event.copy()

    def get_events(self, event_type: str | None = None) -> list[dict]:
        if event_type is None:
            return [event.copy() for event in self.events]

        return [
            event.copy()
            for event in self.events
            if event["event_type"] == event_type
        ]

    def clear_events(self):
        self.events.clear()


AuditLogger = AgentAuditLogger
