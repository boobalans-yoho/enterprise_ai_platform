
import re
from typing import Any


def extract_page_number(text: str) -> int | None:
    """
    Extract page number from text containing markers like [Page 2].
    """
    match = re.search(r"\[Page\s+(\d+)\]", text, re.IGNORECASE)

    if match:
        return int(match.group(1))

    return None


def create_citation(
    source: str,
    page_number: int | None = None,
) -> str:
    """
    Create a readable source citation.
    """
    if page_number is not None:
        return f"[Source: {source}, Page {page_number}]"

    return f"[Source: {source}]"


def add_citations(
    documents: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Add citation metadata to retrieved document chunks.
    """
    cited_documents = []

    for document in documents:
        item = dict(document)

        source = item.get("source", "Unknown document")
        text = item.get("text", "")

        page_number = extract_page_number(text)

        item["page_number"] = page_number
        item["citation"] = create_citation(
            source,
            page_number,
        )

        cited_documents.append(item)

    return cited_documents
