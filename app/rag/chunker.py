
import re
from typing import Any


def clean_text(text: str) -> str:
    """Normalize unnecessary whitespace while preserving page markers."""

    text = text.replace("\r\n", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def chunk_document(
    text: str,
    file_name: str = "unknown",
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    metadata: dict[str, Any] | None = None,
) -> list[dict]:
    """
    Split a document into overlapping chunks.

    Each chunk contains text, chunk ID, source,
    and metadata.
    """

    if not text or not text.strip():
        raise ValueError("Document text cannot be empty")

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be non-negative and smaller than chunk_size"
        )

    cleaned_text = clean_text(text)

    chunks = []
    start = 0
    chunk_id = 0

    while start < len(cleaned_text):
        end = min(start + chunk_size, len(cleaned_text))

        # Prefer ending at a word boundary.
        if end < len(cleaned_text):
            boundary = cleaned_text.rfind(" ", start, end)

            if boundary > start:
                end = boundary

        chunk_text = cleaned_text[start:end].strip()

        if chunk_text:
            chunk_metadata = dict(metadata or {})

            chunk_metadata.update({
                "source": file_name,
                "chunk_id": chunk_id,
                "start_index": start,
                "end_index": end,
            })

            chunks.append({
                "chunk_id": chunk_id,
                "text": chunk_text,
                "source": file_name,
                "metadata": chunk_metadata,
            })

            chunk_id += 1

        if end >= len(cleaned_text):
            break

        start = max(0, end - chunk_overlap)

    return chunks
