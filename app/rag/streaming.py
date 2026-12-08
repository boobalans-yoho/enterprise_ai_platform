
import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi.responses import StreamingResponse


async def stream_text(
    text: str,
    delay: float = 0.02,
) -> AsyncIterator[str]:
    """
    Stream text in small word-by-word chunks.
    """

    if delay < 0:
        raise ValueError("Delay cannot be negative.")

    words = text.split()

    for index, word in enumerate(words):
        chunk = word if index == 0 else " " + word

        yield chunk

        if delay > 0:
            await asyncio.sleep(delay)


async def stream_sse(
    text: str,
    delay: float = 0.02,
) -> AsyncIterator[str]:
    """
    Stream text using Server-Sent Events format.
    """

    async for chunk in stream_text(text, delay):
        data = json.dumps({"content": chunk})
        yield f"data: {data}\n\n"

    yield "data: [DONE]\n\n"


def create_streaming_response(
    text: str,
    delay: float = 0.02,
) -> StreamingResponse:
    """
    Create a FastAPI Server-Sent Events response.
    """

    return StreamingResponse(
        stream_sse(text, delay),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


async def collect_stream(
    text: str,
    delay: float = 0,
) -> str:
    """
    Collect streamed chunks into a single string.
    Useful for testing.
    """

    chunks = []

    async for chunk in stream_text(text, delay):
        chunks.append(chunk)

    return "".join(chunks)
