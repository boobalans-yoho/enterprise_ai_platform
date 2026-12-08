
from sentence_transformers import SentenceTransformer

from app.config import settings


class EmbeddingModel:
    """Generate semantic embeddings using Sentence Transformers."""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self.model = SentenceTransformer(self.model_name)

    def encode_texts(
        self,
        texts: list[str],
    ):
        """Convert multiple text chunks into embeddings."""

        if not texts:
            raise ValueError("Text list cannot be empty")

        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        return embeddings

    def encode_query(self, query: str):
        """Convert a search query into an embedding."""

        if not query or not query.strip():
            raise ValueError("Query cannot be empty")

        embedding = self.model.encode(
            query,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        return embedding


_embedding_instance = None


def get_embedding_model() -> EmbeddingModel:
    """Return a reusable embedding model instance."""

    global _embedding_instance

    if _embedding_instance is None:
        _embedding_instance = EmbeddingModel()

    return _embedding_instance


def generate_embeddings(texts: list[str]):
    """Convenience function to generate embeddings."""

    return get_embedding_model().encode_texts(texts)
