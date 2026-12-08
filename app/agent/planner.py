class AgentPlanner:
    """
    Simple rule-based planner that selects a tool
    based on the user's task.
    """

    def __init__(self, tool_descriptions=None):
        self.tool_descriptions = tool_descriptions or {}

    def plan(self, task: str) -> dict:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty")

        text = task.lower()

        # Specific actions should be checked before generic keywords.
        rules = {
            "sales": ["sales", "revenue", "total sales", "sales report"],
            "knowledge": ["policy", "document", "knowledge", "search"],
            "email": ["email", "send mail", "draft mail"],
            "prediction": ["predict", "churn", "forecast"],
            "external_api": ["weather", "live data", "external data"],
            "crm": ["customer", "crm", "update customer"],
        }

        selected_tool = None

        for tool_name, keywords in rules.items():
            if any(keyword in text for keyword in keywords):
                selected_tool = tool_name
                break

        if selected_tool is None:
            return {
                "status": "needs_clarification",
                "task": task,
                "selected_tool": None,
                "reason": "No matching tool was identified.",
            }

        return {
            "status": "planned",
            "task": task,
            "selected_tool": selected_tool,
            "description": self.tool_descriptions.get(
                selected_tool,
                "Execute the selected operation.",
            ),
        }


Planner = AgentPlanner
