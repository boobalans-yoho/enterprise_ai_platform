import pytest
import requests
from unittest.mock import Mock

from app.rag import generator


def test_empty_query():
    with pytest.raises(ValueError, match="Query cannot be empty"):
        generator.generate_answer("", [{"text": "hello"}])


def test_whitespace_query():
    with pytest.raises(ValueError):
        generator.generate_answer("   ", [{"text": "hello"}])


def test_no_retrieved_chunks():
    result = generator.generate_answer("question", [])

    assert result["status"] == "no_context"
    assert result["sources"] == []
    assert result["answer"] == generator.FALLBACK_ANSWER


def test_missing_api_key(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", None)

    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        generator.generate_answer("question", [{"text": "hello"}])


def test_empty_chunk_text(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")

    result = generator.generate_answer(
        "question",
        [{"text": "   ", "citation": "file.txt"}],
    )

    assert result["status"] == "no_context"
    assert result["sources"] == []


def test_success(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(generator.settings, "OPENROUTER_MODEL", "test-model")

    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": " Grounded answer "}}]
    }

    post = Mock(return_value=response)
    monkeypatch.setattr(generator.requests, "post", post)

    result = generator.generate_answer(
        "What is the revenue?",
        [
            {"text": "Revenue is 100.", "citation": "report.pdf"},
            {"text": "More details.", "citation": "report.pdf"},
            {"text": "Another fact.", "citation": "data.csv"},
        ],
    )

    assert result["status"] == "success"
    assert result["answer"] == "Grounded answer"
    assert result["sources"] == ["report.pdf", "data.csv"]
    assert result["model"] == "test-model"
    assert post.called


def test_empty_answer(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")

    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "choices": [{"message": {"content": "   "}}]
    }
    monkeypatch.setattr(
        generator.requests, "post", Mock(return_value=response)
    )

    with pytest.raises(RuntimeError, match="empty answer"):
        generator.generate_answer("question", [{"text": "context"}])


def test_timeout(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(
        generator.requests,
        "post",
        Mock(side_effect=requests.exceptions.Timeout),
    )

    with pytest.raises(RuntimeError, match="timed out"):
        generator.generate_answer("question", [{"text": "context"}])


def test_http_error(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")

    response = Mock()
    response.status_code = 429
    error = requests.exceptions.HTTPError(response=response)

    mock_response = Mock()
    mock_response.raise_for_status.side_effect = error
    monkeypatch.setattr(
        generator.requests, "post", Mock(return_value=mock_response)
    )

    with pytest.raises(RuntimeError, match="HTTP 429"):
        generator.generate_answer("question", [{"text": "context"}])


def test_http_error_without_response(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")

    error = requests.exceptions.HTTPError()
    mock_response = Mock()
    mock_response.raise_for_status.side_effect = error
    monkeypatch.setattr(
        generator.requests, "post", Mock(return_value=mock_response)
    )

    with pytest.raises(RuntimeError, match="HTTP Unknown"):
        generator.generate_answer("question", [{"text": "context"}])


def test_invalid_response_key(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")

    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {}
    monkeypatch.setattr(
        generator.requests, "post", Mock(return_value=response)
    )

    with pytest.raises(RuntimeError, match="invalid response"):
        generator.generate_answer("question", [{"text": "context"}])


def test_invalid_response_index(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")

    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {"choices": []}
    monkeypatch.setattr(
        generator.requests, "post", Mock(return_value=response)
    )

    with pytest.raises(RuntimeError, match="invalid response"):
        generator.generate_answer("question", [{"text": "context"}])


def test_invalid_response_value_error(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")

    response = Mock()
    response.raise_for_status.return_value = None
    response.json.side_effect = ValueError("bad JSON")
    monkeypatch.setattr(
        generator.requests, "post", Mock(return_value=response)
    )

    with pytest.raises(RuntimeError, match="invalid response"):
        generator.generate_answer("question", [{"text": "context"}])


def test_connection_error(monkeypatch):
    monkeypatch.setattr(generator.settings, "OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(
        generator.requests,
        "post",
        Mock(side_effect=requests.exceptions.ConnectionError),
    )

    with pytest.raises(RuntimeError, match="Unable to connect"):
        generator.generate_answer("question", [{"text": "context"}])
