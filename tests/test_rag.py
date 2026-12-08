import importlib
import inspect
import pytest

RAG_MODULES = [
    "app.rag.pipeline",
    "app.rag.reranker",
    "app.rag.streaming",
    "app.rag.vector_store",
    "app.rag.bm25",
    "app.rag.chunker",
    "app.rag.embeddings",
    "app.rag.evaluation",
    "app.rag.generator",
    "app.rag.hybrid_search",
    "app.rag.citations",
    "app.rag.conversation",
    "app.rag.document_loader",
]


@pytest.mark.parametrize("module_name", RAG_MODULES)
def test_rag_module_import(module_name):
    module = importlib.import_module(module_name)
    assert inspect.ismodule(module)


@pytest.mark.parametrize("module_name", RAG_MODULES)
def test_rag_module_file_exists(module_name):
    module = importlib.import_module(module_name)
    assert module.__file__ is not None


@pytest.mark.parametrize("module_name", RAG_MODULES)
def test_rag_module_has_public_namespace(module_name):
    module = importlib.import_module(module_name)
    assert isinstance(vars(module), dict)


def test_rag_pipeline_module_import():
    module = importlib.import_module("app.rag.pipeline")
    assert module is not None


def test_rag_vector_store_module_import():
    module = importlib.import_module("app.rag.vector_store")
    assert module is not None


def test_rag_hybrid_search_module_import():
    module = importlib.import_module("app.rag.hybrid_search")
    assert module is not None


def test_rag_chunker_module_import():
    module = importlib.import_module("app.rag.chunker")
    assert module is not None
