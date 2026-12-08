import pytest

from app.rag.hybrid_search import HybridSearch


class FakeVectorStore:
    def __init__(self, results=None):
        self.results = results or []
        self.last_query = None
        self.last_top_k = None

    def search(self, query_embedding, top_k=5):
        self.last_query = query_embedding
        self.last_top_k = top_k
        return self.results


class FakeBM25:
    def __init__(self, results=None):
        self.results = results or []
        self.last_query = None
        self.last_top_k = None

    def search(self, query, top_k=5):
        self.last_query = query
        self.last_top_k = top_k
        return self.results


@pytest.fixture
def stores():
    return FakeVectorStore(), FakeBM25()


def make_search(vector_results=None, bm25_results=None, rrf_k=60):
    vector = FakeVectorStore(vector_results)
    bm25 = FakeBM25(bm25_results)
    return HybridSearch(vector, bm25, rrf_k), vector, bm25


def test_initialization(stores):
    vector, bm25 = stores
    search = HybridSearch(vector, bm25)
    assert search.vector_store is vector
    assert search.bm25_search is bm25
    assert search.rrf_k == 60


def test_invalid_rrf_k(stores):
    vector, bm25 = stores
    with pytest.raises(ValueError, match="rrf_k must be positive"):
        HybridSearch(vector, bm25, rrf_k=0)


def test_extract_ids():
    result = HybridSearch.extract_ids(
        "Find CUST-123 and TICKET-456"
    )
    assert set(result) == {"CUST-123", "TICKET-456"}


def test_extract_ids_case_insensitive():
    result = HybridSearch.extract_ids("cust-123 ticket-456")
    assert set(result) == {"CUST-123", "TICKET-456"}


def test_extract_ids_no_matches():
    assert HybridSearch.extract_ids("hello world") == []


def test_extract_ids_duplicate_ids():
    result = HybridSearch.extract_ids("CUST-123 CUST-123")
    assert result == ["CUST-123"]


def test_exact_id_match_in_text():
    result = {"text": "Customer CUST-123 details"}
    assert HybridSearch.exact_id_match(result, ["CUST-123"])


def test_exact_id_match_case_insensitive():
    result = {"text": "customer cust-123 details"}
    assert HybridSearch.exact_id_match(result, ["CUST-123"])


def test_exact_id_match_source_filename():
    result = {"text": "Customer details", "source": "customer_123.txt"}
    assert HybridSearch.exact_id_match(result, ["CUST-123"])


def test_exact_id_no_partial_match():
    result = {"text": "CUST-1234 details"}
    assert not HybridSearch.exact_id_match(result, ["CUST-123"])


def test_exact_id_no_match():
    result = {"text": "Nothing here", "source": "other.txt"}
    assert not HybridSearch.exact_id_match(result, ["CUST-123"])


def test_exact_id_missing_fields():
    assert not HybridSearch.exact_id_match({}, ["CUST-123"])


def test_empty_query(stores):
    vector, bm25 = stores
    search = HybridSearch(vector, bm25)
    with pytest.raises(ValueError, match="Query cannot be empty"):
        search.search("", [1, 0, 0])


def test_whitespace_query(stores):
    vector, bm25 = stores
    search = HybridSearch(vector, bm25)
    with pytest.raises(ValueError, match="Query cannot be empty"):
        search.search("   ", [1, 0, 0])


@pytest.mark.parametrize(
    "top_k,candidate_k",
    [(0, 5), (5, 0), (-1, 5), (5, -1)],
)
def test_invalid_limits(stores, top_k, candidate_k):
    vector, bm25 = stores
    search = HybridSearch(vector, bm25)
    with pytest.raises(ValueError, match="must be positive"):
        search.search("hello", [1, 0, 0], top_k, candidate_k)


def test_empty_results(stores):
    vector, bm25 = stores
    search = HybridSearch(vector, bm25)
    assert search.search("hello", [1, 0, 0]) == []


def test_vector_and_bm25_are_called():
    search, vector, bm25 = make_search()
    search.search("hello", [1, 0, 0], top_k=3, candidate_k=7)
    assert vector.last_query == [1, 0, 0]
    assert vector.last_top_k == 7
    assert bm25.last_query == "hello"
    assert bm25.last_top_k == 7


def test_vector_only_results():
    docs = [{"source": "a.txt", "chunk_id": 1, "text": "apple"}]
    search, _, _ = make_search(vector_results=docs)
    results = search.search("apple", [1, 0, 0])
    assert len(results) == 1
    assert results[0]["text"] == "apple"
    assert results[0]["rrf_score"] == pytest.approx(1 / 61)


def test_bm25_only_results():
    docs = [{"source": "b.txt", "chunk_id": 2, "text": "banana"}]
    search, _, _ = make_search(bm25_results=docs)
    results = search.search("banana", [1, 0, 0])
    assert len(results) == 1
    assert results[0]["text"] == "banana"


def test_fuses_duplicate_documents():
    doc = {"source": "a.txt", "chunk_id": 1, "text": "apple"}
    search, _, _ = make_search([doc], [doc])
    results = search.search("apple", [1, 0, 0])
    assert len(results) == 1
    assert results[0]["rrf_score"] == pytest.approx(2 / 61)


def test_different_chunks_remain_separate():
    vector_doc = {"source": "a.txt", "chunk_id": 1, "text": "first"}
    bm25_doc = {"source": "a.txt", "chunk_id": 2, "text": "second"}
    search, _, _ = make_search([vector_doc], [bm25_doc])
    results = search.search("query", [1, 0, 0])
    assert len(results) == 2


def test_missing_chunk_id_uses_text_as_key():
    doc = {"source": "a.txt", "text": "same content"}
    search, _, _ = make_search([doc], [doc])
    results = search.search("query", [1, 0, 0])
    assert len(results) == 1


def test_missing_source_uses_unknown():
    doc = {"chunk_id": 1, "text": "content"}
    search, _, _ = make_search([doc], [])
    results = search.search("query", [1, 0, 0])
    assert len(results) == 1


def test_exact_customer_id_is_prioritized():
    unrelated = {
        "source": "a.txt",
        "chunk_id": 1,
        "text": "General customer details",
    }
    exact = {
        "source": "b.txt",
        "chunk_id": 2,
        "text": "Details for CUST-123",
    }
    search, _, _ = make_search([unrelated, exact], [])
    results = search.search("Find CUST-123", [1, 0, 0])
    assert results[0]["text"] == exact["text"]


def test_exact_ticket_id_is_prioritized_by_filename():
    unrelated = {
        "source": "general.txt",
        "chunk_id": 1,
        "text": "General details",
    }
    exact = {
        "source": "ticket_456.txt",
        "chunk_id": 2,
        "text": "Ticket details",
    }
    search, _, _ = make_search([unrelated, exact], [])
    results = search.search("Find TICKET-456", [1, 0, 0])
    assert results[0]["text"] == exact["text"]


def test_no_identifier_keeps_rrf_order():
    first = {"source": "a.txt", "chunk_id": 1, "text": "first"}
    second = {"source": "b.txt", "chunk_id": 2, "text": "second"}
    search, _, _ = make_search([first, second], [])
    results = search.search("normal query", [1, 0, 0])
    assert results[0]["text"] == "first"


def test_top_k_limits_final_results():
    docs = [
        {"source": f"{i}.txt", "chunk_id": i, "text": str(i)}
        for i in range(4)
    ]
    search, _, _ = make_search(docs, [])
    results = search.search("query", [1, 0, 0], top_k=2)
    assert len(results) == 2


def test_duplicate_source_text_deduplication():
    first = {"source": "a.txt", "text": "same"}
    second = {"source": "a.txt", "text": "same"}
    search, _, _ = make_search([first], [second])
    results = search.search("query", [1, 0, 0])
    assert len(results) == 1


def test_exact_id_match_respects_identifier_boundaries():
    result = {"text": "X CUST-1234 Y"}
    assert not HybridSearch.exact_id_match(result, ["CUST-123"])


def test_source_suffix_matching():
    result = {"source": "archive_123.TXT"}
    assert HybridSearch.exact_id_match(result, ["CUST-123"])


def test_source_suffix_does_not_match_wrong_number():
    result = {"source": "archive_999.txt"}
    assert not HybridSearch.exact_id_match(result, ["CUST-123"])
