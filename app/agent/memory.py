
from datetime import datetime, timezone
from uuid import uuid4


class AgentMemory:
    """Store and retrieve agent execution memories."""

    def __init__(self, max_memories: int = 1000):
        if max_memories < 1:
            raise ValueError("max_memories must be positive")

        self.max_memories = max_memories
        self.memories = []

    def add_memory(
        self,
        task: str,
        result=None,
        metadata: dict | None = None,
    ) -> dict:

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty")

        memory = {
            "memory_id": str(uuid4()),
            "task": task,
            "result": result,
            "metadata": metadata or {},
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        self.memories.append(memory)

        if len(self.memories) > self.max_memories:
            self.memories.pop(0)

        return memory.copy()

    def get_all(self) -> list[dict]:
        return [item.copy() for item in self.memories]

    def search(self, keyword: str) -> list[dict]:
        if not isinstance(keyword, str) or not keyword.strip():
            raise ValueError("Search keyword cannot be empty")

        keyword = keyword.lower()

        return [
            item.copy()
            for item in self.memories
            if keyword in item["task"].lower()
            or keyword in str(item["result"]).lower()
        ]

    def get_latest(self, limit: int = 5) -> list[dict]:
        if limit < 1:
            raise ValueError("Limit must be positive")

        return [
            item.copy()
            for item in self.memories[-limit:][::-1]
        ]

    def clear(self):
        self.memories.clear()

    def __len__(self):
        return len(self.memories)


Memory = AgentMemory
