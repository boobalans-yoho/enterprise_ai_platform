
def search_knowledge(
    query: str,
    documents: list,
    top_k: int = 5,
) -> dict:
    """Search supplied knowledge documents using keyword matching."""

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty")

    if not isinstance(documents, list):
        raise ValueError("Documents must be a list")

    if top_k < 1:
        raise ValueError("top_k must be positive")

    query_words = set(query.lower().split())
    results = []

    for document in documents:
        if isinstance(document, str):
            content = document
            metadata = {}
        elif isinstance(document, dict):
            content = str(document.get("content", ""))
            metadata = document.get("metadata", {})
        else:
            continue

        if not content.strip():
            continue

        content_words = set(content.lower().split())
        score = len(query_words.intersection(content_words))

        if score > 0:
            results.append({
                "content": content,
                "metadata": metadata,
                "score": score,
            })

    results.sort(key=lambda item: item["score"], reverse=True)

    return {
        "status": "success",
        "query": query,
        "results": results[:top_k],
        "total_matches": len(results),
    }
