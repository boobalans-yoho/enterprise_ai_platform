import asyncio
import importlib
from types import SimpleNamespace
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.rag.conversation import ConversationMessage

agent_module = importlib.import_module("app.rag.api.agent")
chat_module = importlib.import_module("app.rag.api.chat")
health_module = importlib.import_module("app.rag.api.health")
predictions_module = importlib.import_module("app.rag.api.predictions")
search_module = importlib.import_module("app.rag.api.search")


def test_agent_run_endpoint(monkeypatch):
    body = agent_module.AgentRequest(goal="Analyze sales data")

    class FakeDB:
        def __init__(self):
            self.added = []
            self.commits = 0

        def execute(self, statement):
            return None

        def add(self, item):
            self.added.append(item)

        def commit(self):
            self.commits += 1

        def refresh(self, item):
            item.id = 456

        def rollback(self):
            pass

    class FakePlanner:
        def __init__(self, **kwargs):
            pass

        def plan(self, goal):
            return {"selected_tool": "unsupported"}

    monkeypatch.setattr(agent_module, "AgentPlanner", FakePlanner)

    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace()
        )
    )
    db = FakeDB()

    result = asyncio.run(
        agent_module.run_agent(body, request, db)
    )

    assert result["id"] == 456
    assert result["goal"] == "Analyze sales data"
    assert result["status"] == "needs_clarification"
    assert "read-only knowledge searches" in result["message"]
    assert db.added


def test_agent_status_endpoint():
    result = asyncio.run(agent_module.agent_status())

    assert result["status"] == "ready"
    assert result["max_iterations"] == 15
    assert result["available_tools"] == ["knowledge"]


def test_chat_endpoint():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    ConversationMessage.__table__.create(bind=engine)
    TestingSession = sessionmaker(bind=engine)
    db = TestingSession()

    try:
        request = chat_module.ChatRequest(
            message="Explain RAG",
            conversation_id="conversation-123",
        )

        result = asyncio.run(chat_module.chat(request, db))

        assert result["conversation_id"] == "conversation-123"
        assert result["question"] == "Explain RAG"
        assert result["status"] == "received"
        assert "initialized" in result["answer"]
        assert db.query(ConversationMessage).count() == 2
    finally:
        db.close()
        ConversationMessage.__table__.drop(bind=engine)
        engine.dispose()


def test_health_check_database_connected(monkeypatch):
    calls = []

    class FakeConnection:
        def __enter__(self):
            calls.append("connected")
            return self

        def __exit__(self, *args):
            calls.append("closed")

        def execute(self, query):
            calls.append("executed")
            return None

    class FakeEngine:
        def connect(self):
            return FakeConnection()

    monkeypatch.setattr(health_module, "engine", FakeEngine())

    result = health_module.health_check()

    assert result["status"] == "healthy"
    assert result["database"] == "connected"
    assert "running" in result["message"]
    assert calls == ["connected", "executed", "closed"]


def test_health_check_database_failure(monkeypatch):
    class FakeEngine:
        def connect(self):
            raise RuntimeError("Database unavailable")

    monkeypatch.setattr(health_module, "engine", FakeEngine())

    result = health_module.health_check()

    assert result["status"] == "unhealthy"
    assert result["database"] == "disconnected"
    assert result["error"] == "Database unavailable"


def test_prediction_status_endpoint():
    result = predictions_module.prediction_status()

    assert result["status"] == "ready"
    assert result["message"] == "Prediction API is ready"


def test_search_documents_endpoint():
    result = asyncio.run(
        search_module.search_documents(query="employee policy")
    )

    assert result["query"] == "employee policy"
    assert result["results"] == []
    assert "initialized" in result["message"]
