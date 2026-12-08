import pickle

import faiss
import numpy as np
import pytest

from app.rag.vector_store import VectorStore


@pytest.fixture
def store():
    return VectorStore(dimension=3)


def test_initialization(store):
    assert store.dimension == 3
    assert store.index.ntotal == 0
    assert store.documents == []


def test_invalid_dimension():
    with pytest.raises(ValueError, match="dimension must be positive"):
        VectorStore(dimension=0)


def test_add_empty_chunks(store):
    with pytest.raises(ValueError, match="Chunks cannot be empty"):
        store.add_documents([], np.array([[1, 0, 0]]))


def test_add_invalid_embedding_dimensions(store):
    with pytest.raises(ValueError, match="2D array"):
        store.add_documents(
            [{"text": "hello"}],
            np.array([1, 0, 0]),
        )


def test_add_wrong_dimension(store):
    with pytest.raises(ValueError, match="Expected dimension"):
        store.add_documents(
            [{"text": "hello"}],
            np.array([[1, 0]], dtype=np.float32),
        )


def test_add_chunk_embedding_count_mismatch(store):
    with pytest.raises(ValueError, match="must match"):
        store.add_documents(
            [{"text": "one"}, {"text": "two"}],
            np.array([[1, 0, 0]], dtype=np.float32),
        )


def test_add_non_finite_embeddings(store):
    with pytest.raises(ValueError, match="invalid values"):
        store.add_documents(
            [{"text": "hello"}],
            np.array([[np.nan, 0, 1]], dtype=np.float32),
        )


def test_add_documents_success(store):
    chunks = [{"text": "hello"}, {"text": "world"}]
    embeddings = np.array(
        [[1, 0, 0], [0, 1, 0]],
        dtype=np.float32,
    )

    store.add_documents(chunks, embeddings)

    assert store.index.ntotal == 2
    assert len(store.documents) == 2
    assert store.documents[0]["text"] == "hello"


def test_add_documents_copies_chunk_metadata(store):
    chunk = {"text": "hello"}
    store.add_documents(
        [chunk],
        np.array([[1, 0, 0]], dtype=np.float32),
    )

    store.documents[0]["extra"] = "changed"

    assert "extra" not in chunk


def test_search_invalid_top_k(store):
    with pytest.raises(ValueError, match="top_k must be positive"):
        store.search([1, 0, 0], top_k=0)


def test_search_empty_index(store):
    assert store.search([1, 0, 0]) == []


def test_search_dimension_mismatch(store):
    with pytest.raises(ValueError, match="dimension mismatch"):
        store.search([1, 0])


def test_search_non_finite_query(store):
    store.add_documents(
        [{"text": "hello"}],
        np.array([[1, 0, 0]], dtype=np.float32),
    )

    with pytest.raises(ValueError, match="invalid values"):
        store.search([np.nan, 0, 1])


def test_search_success(store):
    chunks = [
        {"text": "apple"},
        {"text": "banana"},
    ]
    embeddings = np.array(
        [[1, 0, 0], [0, 1, 0]],
        dtype=np.float32,
    )

    store.add_documents(chunks, embeddings)

    results = store.search([1, 0, 0], top_k=2)

    assert len(results) == 2
    assert results[0]["text"] == "apple"
    assert isinstance(results[0]["score"], float)
    assert results[0]["score"] == pytest.approx(1.0)


def test_search_limits_results(store):
    store.add_documents(
        [{"text": "one"}, {"text": "two"}],
        np.array([[1, 0, 0], [0, 1, 0]], dtype=np.float32),
    )

    results = store.search([1, 0, 0], top_k=1)

    assert len(results) == 1


def test_save_and_load(store, tmp_path):
    store.add_documents(
        [{"text": "hello"}, {"text": "world"}],
        np.array([[1, 0, 0], [0, 1, 0]], dtype=np.float32),
    )

    saved_path = store.save(str(tmp_path))

    restored = VectorStore(dimension=3)
    count = restored.load(saved_path)

    assert count == 2
    assert restored.index.ntotal == 2
    assert restored.documents == store.documents


def test_load_missing_files(store, tmp_path):
    with pytest.raises(FileNotFoundError, match="not found"):
        store.load(str(tmp_path))


def test_load_dimension_mismatch(store, tmp_path):
    wrong_index = faiss.IndexFlatIP(2)
    faiss.write_index(wrong_index, str(tmp_path / "index.faiss"))

    with open(tmp_path / "documents.pkl", "wb") as file:
        pickle.dump([], file)

    with pytest.raises(ValueError, match="dimension mismatch"):
        store.load(str(tmp_path))


def test_load_document_count_mismatch(store, tmp_path):
    index = faiss.IndexFlatIP(3)
    index.add(np.array([[1, 0, 0]], dtype=np.float32))
    faiss.write_index(index, str(tmp_path / "index.faiss"))

    with open(tmp_path / "documents.pkl", "wb") as file:
        pickle.dump([], file)

    with pytest.raises(ValueError, match="count mismatch"):
        store.load(str(tmp_path))


def test_load_unexpected_index_type(store, tmp_path):
    index = faiss.IndexFlatL2(3)
    index.add(np.array([[1, 0, 0]], dtype=np.float32))
    faiss.write_index(index, str(tmp_path / "index.faiss"))

    with open(tmp_path / "documents.pkl", "wb") as file:
        pickle.dump([{"text": "hello"}], file)

    with pytest.raises(ValueError, match="Unexpected FAISS index type"):
        store.load(str(tmp_path))

def test_search_skips_invalid_faiss_indices(store, monkeypatch):
    store.add_documents(
        [{"text": "hello"}],
        np.array([[1, 0, 0]], dtype=np.float32),
    )

    def fake_search(query, top_k):
        return (
            np.array([[0.9, 0.0]], dtype=np.float32),
            np.array([[0, -1]], dtype=np.int64),
        )

    monkeypatch.setattr(store.index, "search", fake_search)

    results = store.search([1, 0, 0], top_k=2)

    assert len(results) == 1
    assert results[0]["text"] == "hello"
