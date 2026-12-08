import json
import pytest
from unittest.mock import Mock, patch

from app.rag.pipeline import RAGPipeline


@pytest.fixture
def pipeline(tmp_path):
    with patch("app.rag.pipeline.get_embedding_model") as embedding:
        embedding.return_value = Mock()
        embedding.return_value.encode_texts.return_value = [[0.1, 0.2]]
        embedding.return_value.encode_query.return_value = [0.1, 0.2]

        with patch("app.rag.pipeline.VectorStore") as vector:
            vector.return_value.index = None
            vector.return_value.dimension = 2

            with patch("app.rag.pipeline.BM25Search") as bm25:
                bm25.return_value.documents = []

                with patch("app.rag.pipeline.HybridSearch"):
                    with patch("app.rag.pipeline.CrossEncoderReranker"):
                        obj = RAGPipeline(vector_store_path=str(tmp_path / "store"))
                        yield obj


def test_initialization(pipeline):
    assert pipeline.is_indexed is False
    assert pipeline.documents == []
    assert pipeline.chunks == []
    assert pipeline.indexed_paths == set()


def test_ingest_missing_file(pipeline):
    with pytest.raises(FileNotFoundError):
        pipeline.ingest_document("missing.txt")


def test_ingest_unsupported_file(pipeline, tmp_path):
    file = tmp_path / "sample.exe"
    file.write_text("sample")

    with pytest.raises(ValueError, match="Unsupported file type"):
        pipeline.ingest_document(str(file))


def test_ingest_document_success(pipeline, tmp_path):
    file = tmp_path / "sample.txt"
    file.write_text("sample content")

    document = {
        "content": "sample content",
        "file_name": "sample.txt",
        "metadata": {},
    }
    chunks = [{"text": "sample content", "citation": "sample.txt"}]

    with patch("app.rag.pipeline.load_document", return_value=document):
        with patch("app.rag.pipeline.chunk_document", return_value=chunks):
            result = pipeline.ingest_document(str(file))

    assert result["status"] == "indexed"
    assert result["chunks_created"] == 1
    assert pipeline.is_indexed is True
    assert len(pipeline.documents) == 1


def test_ingest_already_indexed(pipeline, tmp_path):
    file = tmp_path / "sample.txt"
    file.write_text("sample")
    pipeline.indexed_paths.add(str(file.resolve()).lower())

    result = pipeline.ingest_document(str(file))

    assert result["status"] == "already_indexed"
    assert result["chunks_created"] == 0


def test_ingest_no_chunks(pipeline, tmp_path):
    file = tmp_path / "empty.txt"
    file.write_text("empty")

    document = {
        "content": "",
        "file_name": "empty.txt",
        "metadata": {},
    }

    with patch("app.rag.pipeline.load_document", return_value=document):
        with patch("app.rag.pipeline.chunk_document", return_value=[]):
            with pytest.raises(ValueError, match="No text chunks"):
                pipeline.ingest_document(str(file))


def test_ingest_directory_missing(pipeline, tmp_path):
    with pytest.raises(NotADirectoryError):
        pipeline.ingest_directory(str(tmp_path / "missing"))


def test_ingest_directory_non_recursive(pipeline, tmp_path):
    (tmp_path / "one.txt").write_text("one")
    (tmp_path / "ignored.exe").write_text("ignored")

    result = pipeline.ingest_directory(str(tmp_path), recursive=False)

    assert len(result) == 1


def test_ingest_directory_recursive(pipeline, tmp_path):
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "nested.txt").write_text("nested")
    (tmp_path / "root.csv").write_text("a,b")

    result = pipeline.ingest_directory(str(tmp_path), recursive=True)

    assert len(result) == 2


def test_ingest_directory_handles_failure(pipeline, tmp_path):
    file = tmp_path / "bad.txt"
    file.write_text("bad")

    with patch.object(
        pipeline,
        "ingest_document",
        side_effect=RuntimeError("ingestion failed"),
    ):
        result = pipeline.ingest_directory(str(tmp_path))

    assert result[0]["status"] == "failed"
    assert "ingestion failed" in result[0]["error"]


def test_search_not_indexed(pipeline):
    with pytest.raises(RuntimeError, match="No documents indexed"):
        pipeline.search("hello")


def test_search_empty_query(pipeline):
    pipeline.is_indexed = True

    with pytest.raises(ValueError, match="Search query"):
        pipeline.search("  ")


@pytest.mark.parametrize("top_k,candidate_k", [(0, 5), (5, 0), (-1, 5)])
def test_search_invalid_limits(pipeline, top_k, candidate_k):
    pipeline.is_indexed = True

    with pytest.raises(ValueError, match="must be positive"):
        pipeline.search("hello", top_k=top_k, candidate_k=candidate_k)


def test_search_with_reranker(pipeline):
    pipeline.is_indexed = True
    results = [{"text": "answer"}]
    pipeline.hybrid_search.search.return_value = results
    pipeline.reranker.rerank.return_value = results

    with patch("app.rag.pipeline.add_citations", return_value=results):
        output = pipeline.search("hello", use_reranker=True)

    assert output == results
    pipeline.reranker.rerank.assert_called_once()


def test_search_without_reranker(pipeline):
    pipeline.is_indexed = True
    results = [{"text": "one"}, {"text": "two"}]
    pipeline.hybrid_search.search.return_value = results

    with patch("app.rag.pipeline.add_citations", side_effect=lambda x: x):
        output = pipeline.search("hello", top_k=1, use_reranker=False)

    assert len(output) == 1


def test_save_not_indexed(pipeline):
    with pytest.raises(RuntimeError, match="no indexed documents"):
        pipeline.save()


def test_save_success(pipeline, tmp_path):
    pipeline.is_indexed = True
    pipeline.documents = [{"file_name": "sample.txt"}]
    pipeline.chunks = [{"text": "hello"}]
    pipeline.indexed_paths = {"sample.txt"}
    pipeline.bm25_search.documents = [{"text": "hello"}]

    result = pipeline.save()

    assert result == str(pipeline.vector_store_path)
    assert pipeline.vector_store.save.called

    bm25_data = json.loads(pipeline.bm25_documents_path.read_text(encoding="utf-8"))
    metadata = json.loads(pipeline.metadata_path.read_text(encoding="utf-8"))

    assert bm25_data == pipeline.bm25_search.documents
    assert metadata["total_chunks"] == 1


def test_load_missing_directory(pipeline):
    with pytest.raises(FileNotFoundError, match="directory not found"):
        pipeline.load()


def test_load_missing_bm25_file(pipeline):
    pipeline.vector_store_path.mkdir()
    with pytest.raises(FileNotFoundError, match="BM25 documents"):
        pipeline.load()


def test_load_missing_metadata(pipeline):
    pipeline.vector_store_path.mkdir()
    pipeline.bm25_documents_path.write_text("[]")

    with pytest.raises(FileNotFoundError, match="metadata"):
        pipeline.load()


def test_load_count_mismatch(pipeline):
    pipeline.vector_store_path.mkdir()
    pipeline.bm25_documents_path.write_text('[{"text":"hello"}]')
    pipeline.metadata_path.write_text("{}")
    pipeline.vector_store.load.return_value = 2

    with pytest.raises(ValueError, match="counts do not match"):
        pipeline.load()


def test_load_empty_chunks(pipeline):
    pipeline.vector_store_path.mkdir()
    pipeline.bm25_documents_path.write_text("[]")
    pipeline.metadata_path.write_text("{}")
    pipeline.vector_store.load.return_value = 0

    with pytest.raises(ValueError, match="list is empty"):
        pipeline.load()


def test_load_success(pipeline):
    pipeline.vector_store_path.mkdir()
    chunks = [{"text": "hello"}]
    pipeline.bm25_documents_path.write_text(json.dumps(chunks))
    pipeline.metadata_path.write_text(json.dumps({
        "documents": [{"file_name": "hello.txt"}],
        "indexed_paths": ["hello.txt"],
    }))
    pipeline.vector_store.load.return_value = 1
    pipeline.vector_store.index = Mock()
    pipeline.vector_store.index.ntotal = 1

    result = pipeline.load()

    assert result["documents_indexed"] == 1
    assert result["chunks_indexed"] == 1
    assert result["is_indexed"] is True


def test_get_stats_empty(pipeline):
    result = pipeline.get_stats()

    assert result["documents_indexed"] == 0
    assert result["chunks_indexed"] == 0
    assert result["vector_count"] == 0
    assert result["is_indexed"] is False


def test_get_stats_with_index(pipeline):
    pipeline.vector_store.index = Mock()
    pipeline.vector_store.index.ntotal = 5
    pipeline.documents = [{"file_name": "one"}]
    pipeline.chunks = [{"text": "one"}]
    pipeline.bm25_search.documents = [{"text": "one"}]
    pipeline.is_indexed = True

    result = pipeline.get_stats()

    assert result["vector_count"] == 5
    assert result["embedding_dimension"] == 2
    assert result["is_indexed"] is True
