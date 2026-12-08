import pytest

from app.rag.evaluation import (
    hit_at_k,
    reciprocal_rank,
    evaluate_retrieval,
)


# Hit@K tests

def test_hit_at_k_relevant_document_found():
    assert hit_at_k(["a", "b", "c"], ["b"], 2) == 1.0


def test_hit_at_k_relevant_document_outside_k():
    assert hit_at_k(["a", "b", "c"], ["c"], 2) == 0.0


def test_hit_at_k_no_relevant_documents():
    assert hit_at_k(["a", "b"], []) == 0.0


def test_hit_at_k_no_retrieved_documents():
    assert hit_at_k([], ["a"]) == 0.0


def test_hit_at_k_multiple_relevant_documents():
    assert hit_at_k(["a", "b", "c"], ["x", "c"], 3) == 1.0


def test_hit_at_k_default_k():
    assert hit_at_k(["a", "b", "c", "d", "e"], ["e"]) == 1.0


@pytest.mark.parametrize("k", [0, -1, -5])
def test_hit_at_k_invalid_k(k):
    with pytest.raises(ValueError, match="k must be greater than zero"):
        hit_at_k(["a"], ["a"], k)


# Reciprocal rank tests

def test_reciprocal_rank_first_result():
    assert reciprocal_rank(["a", "b"], ["a"]) == 1.0


def test_reciprocal_rank_second_result():
    assert reciprocal_rank(["a", "b"], ["b"]) == 0.5


def test_reciprocal_rank_third_result():
    assert reciprocal_rank(["a", "b", "c"], ["c"]) == pytest.approx(1 / 3)


def test_reciprocal_rank_no_match():
    assert reciprocal_rank(["a", "b"], ["c"]) == 0.0


def test_reciprocal_rank_empty_relevant():
    assert reciprocal_rank(["a", "b"], []) == 0.0


def test_reciprocal_rank_empty_retrieved():
    assert reciprocal_rank([], ["a"]) == 0.0


def test_reciprocal_rank_multiple_relevant():
    assert reciprocal_rank(["a", "b", "c"], ["b", "c"]) == 0.5


# Evaluate retrieval tests

def test_evaluate_retrieval_success():
    cases = [
        {"retrieved_ids": ["a", "b"], "relevant_ids": ["a"]},
        {"retrieved_ids": ["x", "b"], "relevant_ids": ["b"]},
    ]

    result = evaluate_retrieval(cases, k=2)

    assert result["hit_at_2"] == 1.0
    assert result["mrr"] == 0.75
    assert result["total_questions"] == 2.0


def test_evaluate_retrieval_empty_cases():
    with pytest.raises(ValueError, match="Test cases cannot be empty"):
        evaluate_retrieval([])


def test_evaluate_retrieval_default_k():
    cases = [
        {"retrieved_ids": ["a"], "relevant_ids": ["a"]}
    ]

    result = evaluate_retrieval(cases)

    assert result["hit_at_5"] == 1.0
    assert result["mrr"] == 1.0
    assert result["total_questions"] == 1.0


def test_evaluate_retrieval_missing_fields():
    result = evaluate_retrieval([{}])

    assert result["hit_at_5"] == 0.0
    assert result["mrr"] == 0.0
    assert result["total_questions"] == 1.0


def test_evaluate_retrieval_no_matches():
    cases = [
        {"retrieved_ids": ["a"], "relevant_ids": ["x"]},
        {"retrieved_ids": ["b"], "relevant_ids": ["y"]},
    ]

    result = evaluate_retrieval(cases)

    assert result["hit_at_5"] == 0.0
    assert result["mrr"] == 0.0


def test_evaluate_retrieval_invalid_k():
    cases = [{"retrieved_ids": ["a"], "relevant_ids": ["a"]}]

    with pytest.raises(ValueError, match="k must be greater than zero"):
        evaluate_retrieval(cases, k=0)
