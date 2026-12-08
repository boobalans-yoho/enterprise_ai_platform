import sys
import types

import numpy as np
import pytest

from app.rag.reranker import CrossEncoderReranker


class FakeCrossEncoder:
    def __init__(self, model_name):
        self.model_name = model_name
        self.received_pairs = None

    def predict(self, pairs):
        self.received_pairs = pairs
        return np.array([0.3, 0.9, 0.5])


@pytest.fixture
def documents():
    return [
        {"text": "Document one", "source": "a.txt"},
        {"text": "Document two", "source": "b.txt"},
        {"text": "Document three", "source": "c.txt"},
    ]


def install_fake_model(monkeypatch):
    fake_module = types.ModuleType("sentence_transformers")
    fake_module.CrossEncoder = FakeCrossEncoder
    monkeypatch.setitem(
        sys.modules,
        "sentence_transformers",
        fake_module,
    )


def test_initialization():
    reranker = CrossEncoderReranker("test-model")
    assert reranker.model_name == "test-model"
    assert reranker.model is None


def test_default_model_name():
    reranker = CrossEncoderReranker()
    assert reranker.model_name == "cross-encoder/ms-marco-MiniLM-L-6-v2"


def test_load_model(monkeypatch):
    install_fake_model(monkeypatch)
    reranker = CrossEncoderReranker("test-model")
    reranker.load_model()
    assert isinstance(reranker.model, FakeCrossEncoder)
    assert reranker.model.model_name == "test-model"


def test_load_model_only_once(monkeypatch):
    install_fake_model(monkeypatch)
    reranker = CrossEncoderReranker()
    reranker.load_model()
    first_model = reranker.model
    reranker.load_model()
    assert reranker.model is first_model


def test_empty_query():
    reranker = CrossEncoderReranker()
    with pytest.raises(ValueError, match="Query cannot be empty"):
        reranker.rerank("", [{"text": "hello"}])


def test_whitespace_query():
    reranker = CrossEncoderReranker()
    with pytest.raises(ValueError, match="Query cannot be empty"):
        reranker.rerank("   ", [{"text": "hello"}])


@pytest.mark.parametrize("top_k", [0, -1, -5])
def test_invalid_top_k(top_k):
    reranker = CrossEncoderReranker()
    with pytest.raises(ValueError, match="greater than zero"):
        reranker.rerank("hello", [{"text": "hello"}], top_k)


def test_empty_documents_does_not_load_model():
    reranker = CrossEncoderReranker()
    assert reranker.rerank("hello", []) == []
    assert reranker.model is None


def test_rerank_success(monkeypatch, documents):
    install_fake_model(monkeypatch)
    reranker = CrossEncoderReranker()

    results = reranker.rerank("hello", documents)

    assert len(results) == 3
    assert results[0]["text"] == "Document two"
    assert results[1]["text"] == "Document three"
    assert results[2]["text"] == "Document one"
    assert results[0]["rerank_score"] == pytest.approx(0.9)


def test_rerank_limits_top_k(monkeypatch, documents):
    install_fake_model(monkeypatch)
    reranker = CrossEncoderReranker()

    results = reranker.rerank("hello", documents, top_k=2)

    assert len(results) == 2
    assert results[0]["text"] == "Document two"


def test_rerank_passes_query_document_pairs(monkeypatch, documents):
    install_fake_model(monkeypatch)
    reranker = CrossEncoderReranker()

    reranker.rerank("find document", documents)

    assert reranker.model.received_pairs == [
        ("find document", "Document one"),
        ("find document", "Document two"),
        ("find document", "Document three"),
    ]


def test_rerank_does_not_modify_original_documents(monkeypatch, documents):
    install_fake_model(monkeypatch)
    reranker = CrossEncoderReranker()

    reranker.rerank("hello", documents)

    assert all("rerank_score" not in doc for doc in documents)


def test_rerank_converts_scores_to_float(monkeypatch, documents):
    install_fake_model(monkeypatch)
    reranker = CrossEncoderReranker()

    results = reranker.rerank("hello", documents)

    assert all(isinstance(item["rerank_score"], float) for item in results)


def test_rerank_reuses_loaded_model(monkeypatch, documents):
    install_fake_model(monkeypatch)
    reranker = CrossEncoderReranker()

    reranker.rerank("first query", documents)
    first_model = reranker.model

    reranker.rerank("second query", documents)

    assert reranker.model is first_model
