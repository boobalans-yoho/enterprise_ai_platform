
from typing import Callable, Any


class ToolRegistry:
    """Register, manage and execute agent tools."""

    def __init__(self):
        self.tools: dict[str, dict[str, Any]] = {}

    def register(
        self,
        name: str,
        function: Callable,
        description: str = "",
        requires_approval: bool = False,
    ) -> dict:

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Tool name cannot be empty")

        if not callable(function):
            raise ValueError("Tool must be callable")

        if name in self.tools:
            raise ValueError(f"Tool already registered: {name}")

        tool = {
            "name": name,
            "function": function,
            "description": description,
            "requires_approval": requires_approval,
        }

        self.tools[name] = tool
        return self.get_tool(name)

    def unregister(self, name: str) -> bool:
        if name not in self.tools:
            return False

        del self.tools[name]
        return True

    def get_tool(self, name: str) -> dict | None:
        tool = self.tools.get(name)

        if tool is None:
            return None

        return tool.copy()

    def get_function(self, name: str) -> Callable:
        tool = self.get_tool(name)

        if tool is None:
            raise KeyError(f"Unknown tool: {name}")

        return tool["function"]

    def list_tools(self) -> list[dict]:
        return [
            {
                "name": tool["name"],
                "description": tool["description"],
                "requires_approval": tool["requires_approval"],
            }
            for tool in self.tools.values()
        ]

    def execute(self, name: str, **kwargs):
        function = self.get_function(name)
        return function(**kwargs)

    def __len__(self):
        return len(self.tools)


AgentToolRegistry = ToolRegistry
