import asyncio
import importlib

import pytest

from app.rag.bm25 import BM25Search, tokenize
from app.services.retry import retry, retry_call

retry_module = importlib.import_module("app.services.retry")


# BM25 TESTS

def test_tokenize_lowercase_and_words():
    assert tokenize("Hello WORLD 123!") == ["hello", "world", "123"]


def test_bm25_rejects_empty_chunks():
    search = BM25Search()
    with pytest.raises(ValueError, match="Chunks cannot be empty"):
        search.add_documents([])


def test_bm25_returns_empty_before_indexing():
    assert BM25Search().search("hello") == []


def test_bm25_rejects_empty_query():
    with pytest.raises(ValueError, match="Search query cannot be empty"):
        BM25Search().search("   ")


def test_bm25_rejects_non_positive_top_k():
    search = BM25Search()
    search.add_documents([{"text": "hello world"}])

    with pytest.raises(ValueError, match="top_k must be positive"):
        search.search("hello", top_k=0)


def test_bm25_returns_empty_for_query_without_tokens():
    search = BM25Search()
    search.add_documents([
        {"text": "hello world", "id": 1},
        {"text": "python programming", "id": 2},
    ])
    assert search.search("!!!") == []


def test_bm25_search_ranking_and_top_k():
    search = BM25Search()
    search.add_documents([
        {"text": "python programming language", "id": 1},
        {"text": "python python python", "id": 2},
        {"text": "cooking recipes", "id": 3},
    ])

    results = search.search("python", top_k=2)

    assert len(results) == 2
    assert results[0]["id"] == 2
    assert all(isinstance(item["score"], float) for item in results)


def test_bm25_add_documents_preserves_previous_documents():
    search = BM25Search()
    search.add_documents([{"text": "first document", "id": 1}])
    search.add_documents([{"text": "second document", "id": 2}])

    assert len(search.documents) == 2
    assert len(search.tokenized_documents) == 2


# RETRY TESTS

def test_retry_success_first_attempt():
    calls = []

    @retry(max_attempts=3, delay=0)
    def operation():
        calls.append(1)
        return "success"

    assert operation() == "success"
    assert len(calls) == 1


def test_retry_after_temporary_failure(monkeypatch):
    calls = []
    delays = []

    monkeypatch.setattr(
        retry_module.time,
        "sleep",
        lambda value: delays.append(value),
    )

    @retry(max_attempts=3, delay=2, backoff=3)
    def operation():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("temporary")
        return "success"

    assert operation() == "success"
    assert len(calls) == 3
    assert delays == [2, 6]


def test_retry_raises_after_max_attempts(monkeypatch):
    calls = []
    delays = []

    monkeypatch.setattr(
        retry_module.time,
        "sleep",
        lambda value: delays.append(value),
    )

    @retry(max_attempts=2, delay=0.5)
    def operation():
        calls.append(1)
        raise RuntimeError("permanent")

    with pytest.raises(RuntimeError, match="permanent"):
        operation()

    assert len(calls) == 2
    assert delays == [0.5]


def test_retry_does_not_catch_unconfigured_exception():
    @retry(max_attempts=3, exceptions=(ValueError,))
    def operation():
        raise TypeError("not configured")

    with pytest.raises(TypeError, match="not configured"):
        operation()


def test_retry_rejects_zero_attempts():
    with pytest.raises(ValueError, match="max_attempts must be at least 1"):
        retry(max_attempts=0)


def test_retry_call_success():
    def add(a, b):
        return a + b

    assert retry_call(add, 10, 20, delay=0) == 30


def test_retry_call_retries_with_kwargs(monkeypatch):
    calls = []

    monkeypatch.setattr(
        retry_module.time,
        "sleep",
        lambda value: None,
    )

    def operation(value):
        calls.append(value)
        if len(calls) == 1:
            raise ConnectionError("temporary")
        return value * 2

    result = retry_call(
        operation,
        value=5,
        max_attempts=2,
        delay=0,
    )

    assert result == 10
    assert len(calls) == 2


def test_retry_call_propagates_final_exception(monkeypatch):
    monkeypatch.setattr(
        retry_module.time,
        "sleep",
        lambda value: None,
    )

    def operation():
        raise RuntimeError("failed")

    with pytest.raises(RuntimeError, match="failed"):
        retry_call(operation, max_attempts=2, delay=0)


def test_retry_preserves_function_metadata():
    @retry(max_attempts=1)
    def sample_function():
        """Sample documentation."""
        return True

    assert sample_function.__name__ == "sample_function"
    assert sample_function.__doc__ == "Sample documentation."
