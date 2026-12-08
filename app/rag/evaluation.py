
from typing import Any


def hit_at_k(
    retrieved_ids: list[str],
    relevant_ids: list[str],
    k: int = 5,
) -> float:
    """Return 1.0 if a relevant document appears in top K."""

    if k <= 0:
        raise ValueError("k must be greater than zero.")

    if not relevant_ids:
        return 0.0

    retrieved_top_k = set(retrieved_ids[:k])

    return float(
        any(doc_id in retrieved_top_k for doc_id in relevant_ids)
    )


def reciprocal_rank(
    retrieved_ids: list[str],
    relevant_ids: list[str],
) -> float:
    """Calculate reciprocal rank of the first relevant result."""

    if not relevant_ids:
        return 0.0

    relevant_set = set(relevant_ids)

    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_set:
            return 1.0 / rank

    return 0.0


def evaluate_retrieval(
    test_cases: list[dict[str, Any]],
    k: int = 5,
) -> dict[str, float]:
    """
    Evaluate retrieval results using Hit@K and MRR.

    Each test case must contain:
    retrieved_ids and relevant_ids.
    """

    if not test_cases:
        raise ValueError("Test cases cannot be empty.")

    hit_scores = []
    reciprocal_ranks = []

    for case in test_cases:
        retrieved = case.get("retrieved_ids", [])
        relevant = case.get("relevant_ids", [])

        hit_scores.append(
            hit_at_k(retrieved, relevant, k)
        )

        reciprocal_ranks.append(
            reciprocal_rank(retrieved, relevant)
        )

    return {
        f"hit_at_{k}": sum(hit_scores) / len(hit_scores),
        "mrr": sum(reciprocal_ranks) / len(reciprocal_ranks),
        "total_questions": float(len(test_cases)),
    }
