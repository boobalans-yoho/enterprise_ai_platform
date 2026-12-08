import asyncio
import json

import pytest
from fastapi.responses import StreamingResponse

from app.rag.streaming import (
    stream_text,
    stream_sse,
    create_streaming_response,
    collect_stream,
)


def test_stream_text_multiple_words():
    async def run():
        return [chunk async for chunk in stream_text("Hello world from AI", delay=0)]

    assert asyncio.run(run()) == ["Hello", " world", " from", " AI"]


def test_stream_text_single_word():
    async def run():
        return [chunk async for chunk in stream_text("Hello", delay=0)]

    assert asyncio.run(run()) == ["Hello"]


def test_stream_text_empty_string():
    async def run():
        return [chunk async for chunk in stream_text("", delay=0)]

    assert asyncio.run(run()) == []


def test_stream_text_whitespace():
    async def run():
        return [chunk async for chunk in stream_text("   ", delay=0)]

    assert asyncio.run(run()) == []


def test_stream_text_negative_delay():
    async def run():
        return [chunk async for chunk in stream_text("Hello", delay=-1)]

    with pytest.raises(ValueError, match="Delay cannot be negative."):
        asyncio.run(run())


def test_stream_text_positive_delay():
    async def run():
        return [chunk async for chunk in stream_text("Hello world", delay=0.001)]

    assert asyncio.run(run()) == ["Hello", " world"]


def test_stream_sse_format():
    async def run():
        return [chunk async for chunk in stream_sse("Hello world", delay=0)]

    chunks = asyncio.run(run())

    assert len(chunks) == 3
    assert chunks[0] == 'data: {"content": "Hello"}\n\n'
    assert chunks[1] == 'data: {"content": " world"}\n\n'
    assert chunks[2] == "data: [DONE]\n\n"


def test_stream_sse_empty_text():
    async def run():
        return [chunk async for chunk in stream_sse("", delay=0)]

    assert asyncio.run(run()) == ["data: [DONE]\n\n"]


def test_stream_sse_json_content():
    async def run():
        return [chunk async for chunk in stream_sse("AI test", delay=0)]

    chunks = asyncio.run(run())
    parsed = json.loads(chunks[0].removeprefix("data: ").strip())

    assert parsed == {"content": "AI"}


def test_create_streaming_response():
    response = create_streaming_response("Hello", delay=0)

    assert isinstance(response, StreamingResponse)
    assert response.media_type == "text/event-stream"
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["connection"] == "keep-alive"
    assert response.headers["x-accel-buffering"] == "no"


def test_create_streaming_response_body_iterator():
    response = create_streaming_response("Hello world", delay=0)
    assert response.body_iterator is not None


def test_collect_stream_multiple_words():
    assert asyncio.run(collect_stream("Hello world from Python")) == "Hello world from Python"


def test_collect_stream_empty_text():
    assert asyncio.run(collect_stream("")) == ""


def test_collect_stream_positive_delay():
    assert asyncio.run(collect_stream("one two three", delay=0.001)) == "one two three"


def test_collect_stream_preserves_spacing():
    assert asyncio.run(collect_stream("  Hello   world  ")) == "Hello world"
