
from pathlib import Path
import pickle

import faiss
import numpy as np


class VectorStore:
    """FAISS-based vector database for document chunks."""

    def __init__(self, dimension: int = 384):
        if dimension <= 0:
            raise ValueError("Vector dimension must be positive")

        self.dimension = dimension
        self.index = faiss.IndexFlatIP(dimension)
        self.documents = []

    def add_documents(self, chunks: list[dict], embeddings):
        """Add document chunks and their embeddings."""

        if not chunks:
            raise ValueError("Chunks cannot be empty")

        vectors = np.asarray(embeddings, dtype=np.float32)

        if vectors.ndim != 2:
            raise ValueError("Embeddings must be a 2D array")

        if vectors.shape[1] != self.dimension:
            raise ValueError(
                f"Expected dimension {self.dimension}, "
                f"received {vectors.shape[1]}"
            )

        if len(chunks) != len(vectors):
            raise ValueError(
                "Number of chunks and embeddings must match"
            )

        if not np.isfinite(vectors).all():
            raise ValueError("Embeddings contain invalid values")

        vectors = vectors.copy()
        faiss.normalize_L2(vectors)

        self.index.add(vectors)
        self.documents.extend(dict(chunk) for chunk in chunks)

    def search(self, query_embedding, top_k: int = 5):
        if top_k <= 0:
            raise ValueError("top_k must be positive")

        query_vector = np.asarray(query_embedding, dtype=np.float32)

        if query_vector.size != self.dimension:
            raise ValueError("Query embedding dimension mismatch")

        query_vector = query_vector.reshape(1, -1)

        if not np.isfinite(query_vector).all():
            raise ValueError("Query embedding contains invalid values")

        if self.index.ntotal == 0:
            return []

        faiss.normalize_L2(query_vector)

        scores, indices = self.index.search(
            query_vector,
            min(top_k, self.index.ntotal),
        )

        results = []

        for score, index in zip(scores[0], indices[0]):
            if index < 0:
                continue

            document = dict(self.documents[index])
            document["score"] = float(score)
            results.append(document)

        return results

    def save(self, directory: str = "models/vector_store") -> str:
        """Persist FAISS index and document metadata."""

        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)

        faiss.write_index(
            self.index,
            str(path / "index.faiss"),
        )

        with open(path / "documents.pkl", "wb") as file:
            pickle.dump(self.documents, file)

        return str(path)

    def load(self, directory: str = "models/vector_store"):
        """Load a previously saved vector store."""

        path = Path(directory)

        index_path = path / "index.faiss"
        documents_path = path / "documents.pkl"

        if not index_path.exists() or not documents_path.exists():
            raise FileNotFoundError(
                "Saved vector store files were not found"
            )

        loaded_index = faiss.read_index(str(index_path))

        with open(documents_path, "rb") as file:
            loaded_documents = pickle.load(file)

        if loaded_index.d != self.dimension:
            raise ValueError("Saved vector dimension mismatch")

        if loaded_index.ntotal != len(loaded_documents):
            raise ValueError("Index and document count mismatch")

        if not isinstance(loaded_index, faiss.IndexFlatIP):
            raise ValueError("Unexpected FAISS index type")

        self.index = loaded_index
        self.documents = loaded_documents

        return len(self.documents)
