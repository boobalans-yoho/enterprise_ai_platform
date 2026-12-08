
import re
from collections import defaultdict


class HybridSearch:
    """
    Hybrid retrieval using:
    1. Semantic vector search
    2. BM25 keyword search
    3. Reciprocal Rank Fusion
    4. Exact customer/ticket ID prioritization
    """

    def __init__(
        self,
        vector_store,
        bm25_search,
        rrf_k: int = 60,
    ):
        if rrf_k <= 0:
            raise ValueError("rrf_k must be positive")

        self.vector_store = vector_store
        self.bm25_search = bm25_search
        self.rrf_k = rrf_k

    @staticmethod
    def extract_ids(query: str) -> list[str]:
        """Extract exact customer and ticket identifiers."""

        pattern = r"\b(?:CUST-\d+|TICKET-\d+)\b"

        return list({
            match.upper()
            for match in re.findall(pattern, query, re.IGNORECASE)
        })

    @staticmethod
    def exact_id_match(result: dict, identifiers: list[str]) -> bool:
        """Check whether a document contains an exact requested ID."""

        text = result.get("text", "").upper()

        source = result.get("source", "").upper()

        for identifier in identifiers:
            if re.search(
                rf"(?<![A-Z0-9]){re.escape(identifier)}(?![A-Z0-9])",
                text
            ):
                return True

        # Source filename is also checked.
        for identifier in identifiers:
            number = identifier.split("-")[-1]

            if source.endswith(f"_{number}.TXT"):
                return True

        return False

    def search(
        self,
        query: str,
        query_embedding,
        top_k: int = 5,
        candidate_k: int = 10,
    ) -> list[dict]:

        if not query or not query.strip():
            raise ValueError("Query cannot be empty")

        if top_k <= 0 or candidate_k <= 0:
            raise ValueError("top_k and candidate_k must be positive")

        vector_results = self.vector_store.search(
            query_embedding,
            top_k=candidate_k,
        )

        bm25_results = self.bm25_search.search(
            query,
            top_k=candidate_k,
        )

        fused_scores = defaultdict(float)
        documents = {}

        for results in (vector_results, bm25_results):
            for rank, result in enumerate(results, start=1):

                key = (
                    result.get("source", "unknown"),
                    result.get("chunk_id", result.get("text", "")),
                )

                fused_scores[key] += 1.0 / (self.rrf_k + rank)

                if key not in documents:
                    documents[key] = dict(result)

        ranked_keys = sorted(
            fused_scores,
            key=lambda key: fused_scores[key],
            reverse=True,
        )

        final_results = []

        for key in ranked_keys:
            result = documents[key]
            result["rrf_score"] = fused_scores[key]
            final_results.append(result)

        # Prioritize exact customer/ticket ID matches.
        identifiers = self.extract_ids(query)

        if identifiers:
            final_results.sort(
                key=lambda result: (
                    self.exact_id_match(result, identifiers),
                    result.get("rrf_score", 0),
                ),
                reverse=True,
            )

        return final_results[:top_k]

