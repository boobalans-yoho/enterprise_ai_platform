
from rank_bm25 import BM25Okapi
import re


def tokenize(text: str) -> list[str]:
    """Convert text into lowercase word tokens."""
    return re.findall(r"\b\w+\b", text.lower())


class BM25Search:
    """Keyword-based document retrieval using BM25."""

    def __init__(self):
        self.documents = []
        self.tokenized_documents = []
        self.index = None

    def add_documents(self, chunks: list[dict]):
        """Add new chunks without removing previously indexed documents."""

        if not chunks:
            raise ValueError("Chunks cannot be empty")

        self.documents.extend(dict(chunk) for chunk in chunks)

        self.tokenized_documents.extend(
            tokenize(chunk["text"])
            for chunk in chunks
        )

        self.index = BM25Okapi(self.tokenized_documents)

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict]:
        """Retrieve matching chunks using BM25 scores."""

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty")

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        if self.index is None:
            return []

        query_tokens = tokenize(query)

        if not query_tokens:
            return []

        scores = self.index.get_scores(query_tokens)

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True,
        )

        results = []

        for index in ranked_indices[:top_k]:
            result = dict(self.documents[index])
            result["score"] = float(scores[index])
            results.append(result)

        return results
