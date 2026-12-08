import asyncio
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.analytics.events import SearchEvent
from app.rag.documents import Document
from app.rag.conversation import ConversationMessage
from app.rag.agent_runs import AgentRun

import app.analytics.api as analytics_module
import app.rag.api.agent as agent_module


# ---------- ANALYTICS TEST DATABASE ----------

@pytest.fixture
def analytics_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    tables = [
        Document.__table__,
        SearchEvent.__table__,
        ConversationMessage.__table__,
        AgentRun.__table__,
    ]

    Base.metadata.create_all(engine, tables=tables)

    TestingSession = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    db = TestingSession()

    try:
        yield db
    finally:
        db.close()
        engine.dispose()


def test_analytics_overview_with_real_records(analytics_db):
    db = analytics_db
    now = datetime.now(timezone.utc)
    recent = now - timedelta(days=1)
    earlier = now - timedelta(days=10)

    db.add_all([
        Document(
            file_name="one.pdf",
            stored_name="one.pdf",
            file_type="pdf",
            file_path="/tmp/one.pdf",
            status="indexed",
        ),
        Document(
            file_name="two.txt",
            stored_name="two.txt",
            file_type="txt",
            file_path="/tmp/two.txt",
            status="uploaded",
        ),
        SearchEvent(created_at=recent),
        SearchEvent(created_at=recent),
        SearchEvent(created_at=earlier),
        ConversationMessage(
            conversation_id="conversation-1",
            role="user",
            content="Question one",
            created_at=recent,
        ),
        ConversationMessage(
            conversation_id="conversation-2",
            role="user",
            content="Question two",
            created_at=recent,
        ),
        ConversationMessage(
            conversation_id="conversation-1",
            role="assistant",
            content="Answer one",
            created_at=recent,
        ),
        AgentRun(goal="Knowledge search", status="completed"),
        AgentRun(goal="Another run", status="running"),
    ])
    db.commit()

    result = asyncio.run(
        analytics_module.analytics_overview(db)
    )

    assert result["documents"]["total"] == 2
    assert result["documents"]["indexed"] == 1
    assert result["documents"]["other"] == 1
    assert {"label": "PDF", "value": 1} in result["documents"]["by_type"]
    assert {"label": "TXT", "value": 1} in result["documents"]["by_type"]

    assert result["search"]["total"] == 3
    assert result["search"]["last_7_days"] == 2
    assert result["search"]["earlier"] == 1
    assert len(result["search"]["daily"]) == 7
    assert sum(x["count"] for x in result["search"]["daily"]) == 2

    assert result["assistant"]["questions"] == 2
    assert result["assistant"]["replies"] == 1
    assert result["assistant"]["conversations"] == 2
    assert sum(x["count"] for x in result["assistant"]["daily"]) == 2

    assert result["agent"]["total"] == 2
    assert {"label": "Completed", "value": 1} in result["agent"]["by_status"]
    assert {"label": "Running", "value": 1} in result["agent"]["by_status"]
    assert result["generated_at"]


def test_analytics_overview_with_empty_database(analytics_db):
    result = asyncio.run(
        analytics_module.analytics_overview(analytics_db)
    )

    assert result["documents"]["total"] == 0
    assert result["documents"]["indexed"] == 0
    assert result["documents"]["other"] == 0
    assert result["documents"]["by_type"] == []

    assert result["search"]["total"] == 0
    assert result["search"]["last_7_days"] == 0
    assert result["search"]["earlier"] == 0
    assert all(x["count"] == 0 for x in result["search"]["daily"])

    assert result["assistant"]["questions"] == 0
    assert result["assistant"]["replies"] == 0
    assert result["assistant"]["conversations"] == 0
    assert all(x["count"] == 0 for x in result["assistant"]["daily"])

    assert result["agent"]["total"] == 0
    assert result["agent"]["by_status"] == []


# ---------- AGENT API TEST HELPERS ----------

class AgentFakeDB:
    def __init__(self, fail_commit_from=None):
        self.added = []
        self.commits = 0
        self.rollbacks = 0
        self.fail_commit_from = fail_commit_from

    def execute(self, statement):
        return None

    def add(self, item):
        self.added.append(item)

    def commit(self):
        self.commits += 1
        if (
            self.fail_commit_from is not None
            and self.commits >= self.fail_commit_from
        ):
            raise RuntimeError("Simulated commit failure")

    def refresh(self, item):
        item.id = 321

    def rollback(self):
        self.rollbacks += 1


class AgentFakeQuery:
    def __init__(self, item):
        self.item = item

    def filter(self, *args):
        return self

    def first(self):
        return self.item


class AgentReadDB:
    def __init__(self, item):
        self.item = item

    def query(self, model):
        return AgentFakeQuery(self.item)


def make_agent_request():
    from types import SimpleNamespace

    class Pipeline:
        def search(self, query, top_k):
            return [{"text": "Grounded customer information"}]

    return SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(rag_pipeline=Pipeline())
        )
    )


class KnowledgePlanner:
    def __init__(self, **kwargs):
        pass

    def plan(self, goal):
        return {"selected_tool": "knowledge"}


class KnowledgeAgent:
    def __init__(self, tools):
        self.tools = tools

    def run(self, task, tool_name, tool_input):
        generated = self.tools[tool_name](**tool_input)
        return {
            "status": "completed",
            "answer": generated["answer"],
            "sources": generated["sources"],
        }


# ---------- AGENT KNOWLEDGE SUCCESS ----------

def test_agent_knowledge_search_success(monkeypatch):
    monkeypatch.setattr(
        agent_module,
        "AgentPlanner",
        KnowledgePlanner,
    )
    monkeypatch.setattr(
        agent_module,
        "AIAgent",
        KnowledgeAgent,
    )
    monkeypatch.setattr(
        agent_module,
        "generate_answer",
        lambda **kwargs: {
            "answer": "Customer information found.",
            "sources": ["customer.pdf, page 1"],
        },
    )

    db = AgentFakeDB()
    body = agent_module.AgentRequest(
        goal="Search the knowledge base for customer information"
    )

    result = asyncio.run(
        agent_module.run_agent(
            body,
            make_agent_request(),
            db,
        )
    )

    assert result["id"] == 321
    assert result["status"] == "completed"
    assert result["answer"] == "Customer information found."
    assert result["planned_tool"] == "knowledge"
    assert db.commits == 3


# ---------- AGENT FAILURE HANDLING ----------

def test_agent_planner_exception_saves_failed_run(monkeypatch):
    class BrokenPlanner:
        def __init__(self, **kwargs):
            pass

        def plan(self, goal):
            raise RuntimeError("Planner failed")

    monkeypatch.setattr(
        agent_module,
        "AgentPlanner",
        BrokenPlanner,
    )

    db = AgentFakeDB()
    body = agent_module.AgentRequest(goal="Search knowledge base")

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            agent_module.run_agent(
                body,
                make_agent_request(),
                db,
            )
        )

    assert error.value.status_code == 500
    assert "Planner failed" in error.value.detail
    assert db.rollbacks == 1
    assert db.commits == 3
    assert db.added[-1].status == "failed"


def test_agent_failed_run_recovery_commit_failure(monkeypatch):
    monkeypatch.setattr(
        agent_module,
        "AgentPlanner",
        KnowledgePlanner,
    )
    monkeypatch.setattr(
        agent_module,
        "AIAgent",
        KnowledgeAgent,
    )
    monkeypatch.setattr(
        agent_module,
        "generate_answer",
        lambda **kwargs: {
            "answer": "Answer",
            "sources": [],
        },
    )

    # Initial two commits succeed. Saving the result and recovery
    # persistence both fail, exercising the nested recovery handler.
    db = AgentFakeDB(fail_commit_from=3)
    body = agent_module.AgentRequest(
        goal="Search knowledge base"
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            agent_module.run_agent(
                body,
                make_agent_request(),
                db,
            )
        )

    assert error.value.status_code == 500
    assert db.commits == 4
    assert db.rollbacks == 2


def test_agent_initial_database_failure(monkeypatch):
    class BrokenDB(AgentFakeDB):
        def execute(self, statement):
            raise RuntimeError("Database unavailable")

    db = BrokenDB()
    body = agent_module.AgentRequest(goal="Search knowledge base")

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            agent_module.run_agent(
                body,
                make_agent_request(),
                db,
            )
        )

    assert error.value.status_code == 500
    assert "Database unavailable" in error.value.detail
    assert db.rollbacks == 1


# ---------- AGENT RUN RETRIEVAL ----------

def test_get_agent_run_not_found():
    db = AgentReadDB(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            agent_module.get_agent_run(999, db)
        )

    assert error.value.status_code == 404
    assert error.value.detail == "Agent run not found."


def test_get_agent_run_with_valid_json():
    created = datetime.now(timezone.utc)
    item = AgentRun(
        id=12,
        goal="Search customer knowledge",
        status="completed",
        result=json.dumps({"answer": "Found"}),
        created_at=created,
    )

    result = asyncio.run(
        agent_module.get_agent_run(12, AgentReadDB(item))
    )

    assert result["id"] == 12
    assert result["status"] == "completed"
    assert result["result"] == {"answer": "Found"}
    assert result["created_at"] == created.isoformat()


def test_get_agent_run_with_invalid_json():
    item = AgentRun(
        id=13,
        goal="Search customer knowledge",
        status="failed",
        result="not valid json",
        created_at=None,
    )

    result = asyncio.run(
        agent_module.get_agent_run(13, AgentReadDB(item))
    )

    assert result["result"] == "not valid json"
    assert result["created_at"] is None


def test_get_agent_run_without_result():
    item = AgentRun(
        id=14,
        goal="Search customer knowledge",
        status="accepted",
        result=None,
        created_at=None,
    )

    result = asyncio.run(
        agent_module.get_agent_run(14, AgentReadDB(item))
    )

    assert result["result"] is None
    assert result["created_at"] is None
