
def fetch_live_data(
    endpoint: str,
    fetcher,
    params: dict | None = None,
) -> dict:
    """Fetch external data using an injected API fetcher."""

    if not endpoint or not isinstance(endpoint, str):
        raise ValueError("Valid endpoint is required")

    if not callable(fetcher):
        raise ValueError("A valid API fetcher function is required")

    try:
        response = fetcher(endpoint, params=params or {})

        return {
            "status": "success",
            "endpoint": endpoint,
            "data": response,
        }

    except Exception as exc:
        return {
            "status": "error",
            "endpoint": endpoint,
            "error": str(exc),
        }
