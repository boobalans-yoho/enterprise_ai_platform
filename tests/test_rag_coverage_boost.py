import pytest

from app.rag.chunker import clean_text, chunk_document
from app.rag.bm25 import tokenize, BM25Search
from app.rag.citations import extract_page_number, create_citation, add_citations
from app.rag.document_loader import load_document


def test_clean_text():
    assert clean_text(" hello   world \r\n\n\n test ") == "hello world " + "\n\n test"


def test_chunk_document_basic():
    chunks = chunk_document("one two three four five", "sample.txt", 10, 2)
    assert chunks
    assert chunks[0]["source"] == "sample.txt"


def test_chunk_document_metadata():
    chunks = chunk_document("hello world", metadata={"department": "sales"})
    assert chunks[0]["metadata"]["department"] == "sales"


@pytest.mark.parametrize("text", ["", "   "])
def test_chunk_empty(text):
    with pytest.raises(ValueError):
        chunk_document(text)


def test_chunk_invalid_size():
    with pytest.raises(ValueError):
        chunk_document("hello", chunk_size=0)


def test_chunk_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_document("hello world", chunk_size=10, chunk_overlap=10)


def test_tokenize():
    assert tokenize("Hello WORLD 123") == ["hello", "world", "123"]


def test_bm25_add_and_search():
    search = BM25Search()
    search.add_documents([
        {"text": "python backend development"},
        {"text": "machine learning model"},
    ])
    results = search.search("python backend")
    assert results
    assert "score" in results[0]


def test_bm25_empty_chunks():
    with pytest.raises(ValueError):
        BM25Search().add_documents([])


def test_bm25_search_without_index():
    assert BM25Search().search("hello") == []


@pytest.mark.parametrize("query", ["", "   "])
def test_bm25_invalid_query(query):
    with pytest.raises(ValueError):
        BM25Search().search(query)


def test_bm25_invalid_top_k():
    with pytest.raises(ValueError):
        BM25Search().search("hello", top_k=0)


def test_extract_page_number():
    assert extract_page_number("Text [Page 12] content") == 12


def test_extract_page_number_missing():
    assert extract_page_number("No page marker") is None


def test_create_citation_with_page():
    assert create_citation("policy.pdf", 2) == "[Source: policy.pdf, Page 2]"


def test_create_citation_without_page():
    assert create_citation("policy.txt") == "[Source: policy.txt]"


def test_add_citations():
    result = add_citations([{"source": "policy.pdf", "text": "[Page 3] Leave policy"}])
    assert result[0]["citation"] == "[Source: policy.pdf, Page 3]"


def test_add_citations_missing_fields():
    result = add_citations([{}])
    assert result[0]["citation"] == "[Source: Unknown document]"


def test_load_txt(tmp_path):
    file = tmp_path / "sample.txt"
    file.write_text("Enterprise AI platform", encoding="utf-8")
    result = load_document(str(file))
    assert result["content"] == "Enterprise AI platform"
    assert result["file_type"] == "txt"


def test_load_csv(tmp_path):
    file = tmp_path / "sample.csv"
    file.write_text("name,value\nA,10\nB,20", encoding="utf-8")
    result = load_document(str(file))
    assert "A" in result["content"]


def test_load_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_document(str(tmp_path / "missing.txt"))


def test_load_unsupported_file(tmp_path):
    file = tmp_path / "sample.json"
    file.write_text('{"a": 1}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_document(str(file))


def test_load_empty_txt(tmp_path):
    file = tmp_path / "empty.txt"
    file.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        load_document(str(file))
