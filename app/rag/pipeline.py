
from pathlib import Path
from typing import Any
import json

from app.rag.document_loader import load_document
from app.rag.chunker import chunk_document
from app.rag.embeddings import get_embedding_model
from app.rag.vector_store import VectorStore
from app.rag.bm25 import BM25Search
from app.rag.hybrid_search import HybridSearch
from app.rag.reranker import CrossEncoderReranker
from app.rag.citations import add_citations


class RAGPipeline:
    """
    End-to-end Retrieval Augmented Generation pipeline.

    Document loading -> Chunking -> Embeddings ->
    FAISS + BM25 -> Hybrid Search -> Reranking -> Citations.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 150,
        vector_store_path: str = "models/vector_store",
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        self.vector_store_path = Path(vector_store_path)
        self.bm25_documents_path = (
            self.vector_store_path / "bm25_documents.json"
        )
        self.metadata_path = (
            self.vector_store_path / "pipeline_metadata.json"
        )

        self.embedding_model = get_embedding_model()

        self.vector_store = VectorStore()
        self.bm25_search = BM25Search()

        self.hybrid_search = HybridSearch(
            vector_store=self.vector_store,
            bm25_search=self.bm25_search,
        )

        self.reranker = CrossEncoderReranker()

        self.documents: list[dict[str, Any]] = []
        self.chunks: list[dict[str, Any]] = []
        self.indexed_paths: set[str] = set()

        self.is_indexed = False

    def ingest_document(self, file_path: str) -> dict[str, Any]:
        """Load, chunk, and index one document."""

        path = Path(file_path).resolve()

        if not path.exists() or not path.is_file():
            raise FileNotFoundError(
                f"Document not found: {file_path}"
            )

        if path.suffix.lower() not in {
            ".pdf", ".docx", ".txt", ".csv"
        }:
            raise ValueError(
                f"Unsupported file type: {path.suffix}"
            )

        path_key = str(path).lower()

        if path_key in self.indexed_paths:
            return {
                "file_name": path.name,
                "chunks_created": 0,
                "total_chunks": len(self.chunks),
                "status": "already_indexed",
            }

        document = load_document(str(path))

        chunks = chunk_document(
            text=document["content"],
            file_name=document["file_name"],
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            metadata=document.get("metadata", {}),
        )

        if not chunks:
            raise ValueError(
                "No text chunks were generated."
            )

        texts = [chunk["text"] for chunk in chunks]

        embeddings = self.embedding_model.encode_texts(texts)

        self.vector_store.add_documents(chunks, embeddings)
        self.bm25_search.add_documents(chunks)

        self.documents.append(document)
        self.chunks.extend(chunks)
        self.indexed_paths.add(path_key)

        self.is_indexed = True

        return {
            "file_name": document["file_name"],
            "chunks_created": len(chunks),
            "total_chunks": len(self.chunks),
            "status": "indexed",
        }

    def ingest_directory(
        self,
        directory_path: str,
        recursive: bool = True,
    ) -> list[dict[str, Any]]:
        """Ingest supported documents from a directory."""

        directory = Path(directory_path)

        if not directory.exists() or not directory.is_dir():
            raise NotADirectoryError(
                f"Directory not found: {directory_path}"
            )

        supported_extensions = {
            ".pdf", ".docx", ".txt", ".csv"
        }

        if recursive:
            files = [
                path
                for path in directory.rglob("*")
                if path.is_file()
                and path.suffix.lower() in supported_extensions
            ]
        else:
            files = [
                path
                for path in directory.iterdir()
                if path.is_file()
                and path.suffix.lower() in supported_extensions
            ]

        results = []

        for file_path in sorted(files):
            try:
                results.append(
                    self.ingest_document(str(file_path))
                )
            except Exception as exc:
                results.append({
                    "file_name": file_path.name,
                    "status": "failed",
                    "error": str(exc),
                })

        return results

    def search(
        self,
        query: str,
        top_k: int = 5,
        candidate_k: int = 10,
        use_reranker: bool = True,
    ) -> list[dict[str, Any]]:
        """Retrieve relevant chunks and attach citations."""

        if not self.is_indexed:
            raise RuntimeError(
                "No documents indexed. Ingest documents first."
            )

        if not query or not query.strip():
            raise ValueError(
                "Search query cannot be empty."
            )

        if top_k <= 0 or candidate_k <= 0:
            raise ValueError(
                "top_k and candidate_k must be positive."
            )

        query_embedding = self.embedding_model.encode_query(query)

        results = self.hybrid_search.search(
            query=query,
            query_embedding=query_embedding,
            top_k=candidate_k if use_reranker else top_k,
            candidate_k=candidate_k,
        )

        if use_reranker and results:
            results = self.reranker.rerank(
                query=query,
                documents=results,
                top_k=top_k,
            )
        else:
            results = results[:top_k]

        return add_citations(results)

    def save(self) -> str:
        """Save FAISS index, BM25 documents and metadata."""

        if not self.is_indexed:
            raise RuntimeError(
                "There are no indexed documents to save."
            )

        self.vector_store_path.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.vector_store.save(
            str(self.vector_store_path)
        )

        with open(
            self.bm25_documents_path,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                self.bm25_search.documents,
                file,
                ensure_ascii=False,
                indent=2,
            )

        metadata = {
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "documents": self.documents,
            "indexed_paths": list(self.indexed_paths),
            "total_chunks": len(self.chunks),
        }

        with open(
            self.metadata_path,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                metadata,
                file,
                ensure_ascii=False,
                indent=2,
            )

        return str(self.vector_store_path)

    def load(self) -> dict[str, Any]:
        """Restore FAISS, BM25 and pipeline metadata."""

        if not self.vector_store_path.exists():
            raise FileNotFoundError(
                "Saved vector store directory not found."
            )

        if not self.bm25_documents_path.exists():
            raise FileNotFoundError(
                "Saved BM25 documents not found."
            )

        if not self.metadata_path.exists():
            raise FileNotFoundError(
                "Pipeline metadata not found."
            )

        # Restore FAISS.
        restored_count = self.vector_store.load(
            str(self.vector_store_path)
        )

        # Restore BM25.
        with open(
            self.bm25_documents_path,
            "r",
            encoding="utf-8",
        ) as file:
            saved_chunks = json.load(file)

        if len(saved_chunks) != restored_count:
            raise ValueError(
                "FAISS and BM25 document counts do not match."
            )

        if not saved_chunks:
            raise ValueError(
                "Saved BM25 document list is empty."
            )

        self.bm25_search = BM25Search()
        self.bm25_search.add_documents(saved_chunks)

        # Restore pipeline metadata.
        with open(
            self.metadata_path,
            "r",
            encoding="utf-8",
        ) as file:
            metadata = json.load(file)

        self.documents = metadata.get("documents", [])
        self.chunks = saved_chunks

        self.indexed_paths = set(
            metadata.get("indexed_paths", [])
        )

        self.is_indexed = restored_count > 0

        # Reconnect hybrid search to restored indexes.
        self.hybrid_search = HybridSearch(
            vector_store=self.vector_store,
            bm25_search=self.bm25_search,
        )

        return self.get_stats()

    def get_stats(self) -> dict[str, Any]:
        """Return indexing statistics."""

        vector_count = (
            self.vector_store.index.ntotal
            if self.vector_store.index is not None
            else 0
        )

        return {
            "documents_indexed": len(self.documents),
            "chunks_indexed": len(self.chunks),
            "bm25_documents": len(self.bm25_search.documents),
            "vector_count": vector_count,
            "embedding_dimension": self.vector_store.dimension,
            "is_indexed": self.is_indexed,
        }
