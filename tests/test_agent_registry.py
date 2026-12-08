import pytest

from app.agent.registry import ToolRegistry, AgentToolRegistry


def sample_tool(value=1):
    return value * 2


def test_registry_initialization():
    registry = ToolRegistry()
    assert registry.tools == {}
    assert len(registry) == 0


def test_register_tool_success():
    registry = ToolRegistry()
    result = registry.register("double", sample_tool, "Double a number")

    assert result["name"] == "double"
    assert result["function"] is sample_tool
    assert result["description"] == "Double a number"
    assert result["requires_approval"] is False
    assert "double" in registry.tools


def test_register_tool_with_approval():
    registry = ToolRegistry()
    result = registry.register(
        "delete",
        sample_tool,
        "Delete data",
        requires_approval=True,
    )
    assert result["requires_approval"] is True


@pytest.mark.parametrize("name", ["", " ", "   ", None, 123])
def test_register_invalid_name(name):
    registry = ToolRegistry()
    with pytest.raises(ValueError, match="Tool name cannot be empty"):
        registry.register(name, sample_tool)


def test_register_non_callable():
    registry = ToolRegistry()
    with pytest.raises(ValueError, match="Tool must be callable"):
        registry.register("invalid", 123)


def test_register_duplicate_tool():
    registry = ToolRegistry()
    registry.register("double", sample_tool)

    with pytest.raises(ValueError, match="Tool already registered"):
        registry.register("double", sample_tool)


def test_unregister_existing_tool():
    registry = ToolRegistry()
    registry.register("double", sample_tool)

    assert registry.unregister("double") is True
    assert len(registry) == 0


def test_unregister_missing_tool():
    registry = ToolRegistry()
    assert registry.unregister("missing") is False


def test_get_tool_existing():
    registry = ToolRegistry()
    registry.register("double", sample_tool)

    result = registry.get_tool("double")
    assert result["name"] == "double"


def test_get_tool_returns_copy():
    registry = ToolRegistry()
    registry.register("double", sample_tool)

    result = registry.get_tool("double")
    result["description"] = "Modified"

    assert registry.get_tool("double")["description"] == ""


def test_get_tool_missing():
    registry = ToolRegistry()
    assert registry.get_tool("missing") is None


def test_get_function_existing():
    registry = ToolRegistry()
    registry.register("double", sample_tool)

    assert registry.get_function("double") is sample_tool


def test_get_function_unknown():
    registry = ToolRegistry()

    with pytest.raises(KeyError, match="Unknown tool"):
        registry.get_function("missing")


def test_list_tools_empty():
    registry = ToolRegistry()
    assert registry.list_tools() == []


def test_list_tools_returns_public_details():
    registry = ToolRegistry()
    registry.register("double", sample_tool, "Double value")
    registry.register("delete", sample_tool, "Delete data", True)

    result = registry.list_tools()

    assert result == [
        {
            "name": "double",
            "description": "Double value",
            "requires_approval": False,
        },
        {
            "name": "delete",
            "description": "Delete data",
            "requires_approval": True,
        },
    ]


def test_execute_tool():
    registry = ToolRegistry()
    registry.register("double", sample_tool)

    assert registry.execute("double", value=10) == 20


def test_execute_unknown_tool():
    registry = ToolRegistry()

    with pytest.raises(KeyError):
        registry.execute("missing")


def test_registry_length():
    registry = ToolRegistry()
    registry.register("one", sample_tool)
    registry.register("two", sample_tool)

    assert len(registry) == 2


def test_agent_tool_registry_alias():
    assert AgentToolRegistry is ToolRegistry
