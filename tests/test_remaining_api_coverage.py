import asyncio
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import UploadFile

import app.main as main_module
import app.rag.api.agent as agent_module
import app.rag.api.chat as chat_module
import app.rag.api.documents as documents_module
import app.rag.api.search as search_module


# ---------- Shared test helpers ----------

class FakeDB:
    def __init__(self, documents=None, fail_query=False):
        self.documents = documents or []
        self.fail_query = fail_query
        self.added = []
        self.commits = 0
        self.rollbacks = 0

    def query(self, model):
        if self.fail_query:
            raise RuntimeError("Database query failed")
        return SimpleNamespace(all=lambda: self.documents)

    def execute(self, statement):
        return None

    def add(self, item):
        self.added.append(item)

    def commit(self):
        self.commits += 1

    def refresh(self, item):
        item.id = 123

    def rollback(self):
        self.rollbacks += 1


def make_request(pipeline=None):
    state = SimpleNamespace()
    if pipeline is not None:
        state.rag_pipeline = pipeline
    return SimpleNamespace(app=SimpleNamespace(state=state))


def make_upload(filename="sample.txt", content=b"sample document"):
    return UploadFile(filename=filename, file=BytesIO(content))


# ---------- MAIN LIFESPAN ----------

@pytest.mark.parametrize("load_error", [None, FileNotFoundError("No index")])
def test_lifespan_create_tables_and_pipeline_load(monkeypatch, load_error):
    calls = []

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def exec_driver_sql(self, query):
            calls.append(query)

    class FakeEngine:
        _run_ddl_visitor = True

        def connect(self):
            return FakeConnection()

        def dispose(self):
            calls.append("disposed")

    class FakePipeline:
        def load(self):
            calls.append("loaded")
            if load_error:
                raise load_error

    monkeypatch.setattr(main_module, "engine", FakeEngine())
    monkeypatch.setattr(main_module, "RAGPipeline", FakePipeline)

    create_calls = []
    monkeypatch.setattr(
        main_module.Base.metadata,
        "create_all",
        lambda bind: create_calls.append(bind),
    )

    async def run():
        async with main_module.lifespan(main_module.app):
            assert isinstance(main_module.app.state.rag_pipeline, FakePipeline)

    asyncio.run(run())

    assert len(create_calls) == 1
    assert "SELECT 1" in calls
    assert "disposed" in calls
    assert "loaded" in calls


# ---------- AGENT API ----------

def test_agent_run_database_success(monkeypatch):
    db = FakeDB()
    body = agent_module.AgentRequest(goal="Analyze customer trends")

    class FakePlanner:
        def __init__(self, **kwargs):
            pass

        def plan(self, goal):
            return {"selected_tool": "unsupported"}

    monkeypatch.setattr(agent_module, "AgentPlanner", FakePlanner)

    result = asyncio.run(
        agent_module.run_agent(
            body,
            make_request(),
            db,
        )
    )

    assert result["id"] == 123
    assert result["goal"] == "Analyze customer trends"
    assert result["status"] == "needs_clarification"
    assert len(db.added) >= 1
    assert db.commits >= 2


# ---------- CHAT API ----------

def test_chat_pipeline_returns_no_results(monkeypatch):
    saved = []
    monkeypatch.setattr(
        chat_module,
        "save_message",
        lambda **kwargs: saved.append(kwargs),
    )

    class FakePipeline:
        def search(self, query, top_k):
            return []

    monkeypatch.setattr(
        chat_module,
        "generate_answer",
        lambda **kwargs: {
            "answer": "I could not find relevant information in the indexed documents.",
            "sources": [],
            "status": "success",
            "model": "test-model",
        },
    )

    db = FakeDB()
    request = make_request(FakePipeline())
    body = chat_module.ChatRequest(message="Find policy details")

    result = asyncio.run(chat_module.chat(body, db, request))

    assert result["status"] == "success"
    assert result["total_results"] == 0
    assert "could not find" in result["answer"]
    assert len(saved) == 2


def test_chat_pipeline_returns_results(monkeypatch):
    monkeypatch.setattr(chat_module, "save_message", lambda **kwargs: None)
    monkeypatch.setattr(
        chat_module,
        "generate_answer",
        lambda **kwargs: {
            "answer": "First result and Third result are relevant.",
            "sources": [
                "policy.pdf p.1",
                "policy.pdf p.2",
                "policy.pdf p.3",
                "policy.pdf p.4",
            ],
            "status": "success",
            "model": "test-model",
        },
    )

    class FakePipeline:
        def search(self, query, top_k):
            return [
                {"text": "First result", "citation": "policy.pdf p.1"},
                {"text": "Second result", "citation": "policy.pdf p.2"},
                {"text": "Third result", "citation": "policy.pdf p.3"},
                {"text": "Fourth result", "citation": "policy.pdf p.4"},
            ]

    body = chat_module.ChatRequest(message="Find leave policy")
    result = asyncio.run(
        chat_module.chat(body, FakeDB(), make_request(FakePipeline()))
    )

    assert result["status"] == "success"
    assert result["total_results"] == 4
    assert len(result["sources"]) == 4
    assert "First result" in result["answer"]
    assert "Third result" in result["answer"]
    assert "Fourth result" not in result["answer"]


def test_chat_pipeline_exception_rolls_back(monkeypatch):
    monkeypatch.setattr(chat_module, "save_message", lambda **kwargs: None)

    class BrokenPipeline:
        def search(self, query, top_k):
            raise RuntimeError("Search failed")

    db = FakeDB()
    body = chat_module.ChatRequest(message="Cause an error")

    with pytest.raises(Exception) as error:
        asyncio.run(
            chat_module.chat(body, db, make_request(BrokenPipeline()))
        )

    assert "Chat processing failed" in str(error.value)
    assert db.rollbacks == 1


# ---------- SEARCH API ----------

def test_search_pipeline_returns_results():
    class FakePipeline:
        def search(self, query, top_k):
            return [{"text": "Relevant result"}]

    result = asyncio.run(
        search_module.search_documents(
            query="customer policy",
            top_k=5,
            request=make_request(FakePipeline()),
            db=FakeDB(),
        )
    )

    assert result["total_results"] == 1
    assert result["results"][0]["text"] == "Relevant result"


def test_search_pipeline_runtime_error():
    class BrokenPipeline:
        def search(self, query, top_k):
            raise RuntimeError("Index unavailable")

    with pytest.raises(Exception) as error:
        asyncio.run(
            search_module.search_documents(
                query="customer policy",
                request=make_request(BrokenPipeline()),
            )
        )

    assert "Index unavailable" in str(error.value)


def test_search_pipeline_value_error():
    class BrokenPipeline:
        def search(self, query, top_k):
            raise ValueError("Invalid query")

    with pytest.raises(Exception) as error:
        asyncio.run(
            search_module.search_documents(
                query="customer policy",
                request=make_request(BrokenPipeline()),
            )
        )

    assert "Invalid query" in str(error.value)


# ---------- DOCUMENT UPLOAD API ----------

def test_document_upload_index_success(monkeypatch, tmp_path):
    monkeypatch.setattr(documents_module, "DOCUMENT_DIR", tmp_path)

    class FakePipeline:
        def ingest_document(self, path):
            assert Path(path).exists()
            return {"chunks_created": 2}

        def save(self):
            return None

    db = FakeDB()
    upload = make_upload()

    result = asyncio.run(
        documents_module.upload_document(
            request=make_request(FakePipeline()),
            file=upload,
            db=db,
        )
    )

    assert result["status"] == "indexed"
    assert result["document_id"] == 123
    assert result["indexing"]["chunks_created"] == 2
    assert db.commits == 2
    assert len(db.added) == 1
    assert db.added[0].status == "indexed"
    assert upload.file.closed


def test_document_upload_duplicate_is_prevented(monkeypatch, tmp_path):
    monkeypatch.setattr(documents_module, "DOCUMENT_DIR", tmp_path)

    existing_file = tmp_path / "existing.txt"
    existing_file.write_bytes(b"same document")

    existing = SimpleNamespace(
        file_path=str(existing_file),
        id=77,
        file_name="existing.txt",
    )
    db = FakeDB(documents=[existing])
    upload = make_upload(content=b"same document")

    result = asyncio.run(
        documents_module.upload_document(
            request=make_request(SimpleNamespace()),
            file=upload,
            db=db,
        )
    )

    assert result["status"] == "duplicate"
    assert result["document_id"] == 77
    assert result["duplicate_prevented"] is True
    assert len(list(tmp_path.glob("*.txt"))) == 1
    assert upload.file.closed


def test_document_upload_index_failure_rolls_back(monkeypatch, tmp_path):
    monkeypatch.setattr(documents_module, "DOCUMENT_DIR", tmp_path)

    class BrokenPipeline:
        def ingest_document(self, path):
            raise RuntimeError("Indexing failed")

        def save(self):
            pass

    db = FakeDB()
    upload = make_upload()

    with pytest.raises(Exception) as error:
        asyncio.run(
            documents_module.upload_document(
                request=make_request(BrokenPipeline()),
                file=upload,
                db=db,
            )
        )

    assert "Document indexing failed" in str(error.value)
    assert db.rollbacks == 1
    assert list(tmp_path.iterdir()) == []
    assert upload.file.closed


def test_document_upload_database_failure_rolls_back(monkeypatch, tmp_path):
    monkeypatch.setattr(documents_module, "DOCUMENT_DIR", tmp_path)

    db = FakeDB(fail_query=True)
    upload = make_upload()

    with pytest.raises(RuntimeError, match="Database query failed"):
        asyncio.run(
            documents_module.upload_document(
                request=make_request(SimpleNamespace()),
                file=upload,
                db=db,
            )
        )

    assert db.rollbacks == 1
    assert list(tmp_path.iterdir()) == []
    assert upload.file.closed


def test_document_upload_absolute_existing_file_without_duplicate(monkeypatch, tmp_path):
    monkeypatch.setattr(documents_module, "DOCUMENT_DIR", tmp_path)

    different_file = tmp_path / "different.txt"
    different_file.write_bytes(b"other content")

    existing = SimpleNamespace(
        file_path=str(different_file.resolve()),
        id=88,
        file_name="different.txt",
    )
    db = FakeDB(documents=[existing])

    class FakePipeline:
        def ingest_document(self, path):
            return {"chunks_created": 1}

        def save(self):
            pass

    upload = make_upload(content=b"new unique content")
    result = asyncio.run(
        documents_module.upload_document(
            request=make_request(FakePipeline()),
            file=upload,
            db=db,
        )
    )

    assert result["status"] == "indexed"
    assert result["document_id"] == 123
    assert db.commits == 2

# ---------- ADDITIONAL CHAT / SEARCH COVERAGE ----------

def test_chat_generation_runtime_error_returns_fallback(monkeypatch):
    monkeypatch.setattr(chat_module, "save_message", lambda **kwargs: None)

    class FakePipeline:
        def search(self, query, top_k):
            return [
                {
                    "text": "Relevant policy content",
                    "citation": "policy.pdf p.2",
                }
            ]

    def broken_generator(**kwargs):
        raise RuntimeError("LLM service unavailable")

    monkeypatch.setattr(chat_module, "generate_answer", broken_generator)

    body = chat_module.ChatRequest(message="Explain the policy")
    result = asyncio.run(
        chat_module.chat(
            body,
            FakeDB(),
            make_request(FakePipeline()),
        )
    )

    assert result["status"] == "generation_unavailable"
    assert result["total_results"] == 1
    assert result["sources"]
    assert "model" not in result


def test_search_database_logging_failure_still_returns_results():
    class BrokenLoggingDB(FakeDB):
        def commit(self):
            raise RuntimeError("Analytics database unavailable")

    class FakePipeline:
        def search(self, query, top_k):
            return [{"text": "Relevant customer policy"}]

    db = BrokenLoggingDB()

    result = asyncio.run(
        search_module.search_documents(
            query="customer policy",
            top_k=5,
            request=make_request(FakePipeline()),
            db=db,
        )
    )

    assert result["total_results"] == 1
    assert result["results"][0]["text"] == "Relevant customer policy"
    assert db.rollbacks == 1


# ---------- ADDITIONAL CHAT / SEARCH COVERAGE ----------

def test_chat_generation_runtime_error_returns_fallback(monkeypatch):
    monkeypatch.setattr(chat_module, "save_message", lambda **kwargs: None)

    class FakePipeline:
        def search(self, query, top_k):
            return [
                {
                    "text": "Relevant policy content",
                    "citation": "policy.pdf p.2",
                }
            ]

    def broken_generator(**kwargs):
        raise RuntimeError("LLM service unavailable")

    monkeypatch.setattr(chat_module, "generate_answer", broken_generator)

    body = chat_module.ChatRequest(message="Explain the policy")
    result = asyncio.run(
        chat_module.chat(
            body,
            FakeDB(),
            make_request(FakePipeline()),
        )
    )

    assert result["status"] == "generation_unavailable"
    assert result["total_results"] == 1
    assert result["sources"]
    assert "model" not in result


def test_search_database_logging_failure_still_returns_results():
    class BrokenLoggingDB(FakeDB):
        def commit(self):
            raise RuntimeError("Analytics database unavailable")

    class FakePipeline:
        def search(self, query, top_k):
            return [{"text": "Relevant customer policy"}]

    db = BrokenLoggingDB()

    result = asyncio.run(
        search_module.search_documents(
            query="customer policy",
            top_k=5,
            request=make_request(FakePipeline()),
            db=db,
        )
    )

    assert result["total_results"] == 1
    assert result["results"][0]["text"] == "Relevant customer policy"
    assert db.rollbacks == 1

