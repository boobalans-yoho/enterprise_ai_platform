import json
import urllib.error
from unittest.mock import Mock, patch

import pytest

from app.services.llm_client import (
    LLMClient,
    LLMClientError,
    TransientLLMError,
    get_llm_client,
    chat_completion,
    generate_completion,
)


@pytest.fixture
def client():
    return LLMClient(
        api_key="test-key",
        model="test-model",
        base_url="https://example.com/",
        timeout=5,
    )


def test_client_initialization_from_arguments():
    instance = LLMClient(
        api_key="key",
        model="model",
        base_url="https://example.com///",
        timeout=10,
    )
    assert instance.api_key == "key"
    assert instance.model == "model"
    assert instance.base_url == "https://example.com"
    assert instance.timeout == 10


def test_client_initialization_from_environment(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "env-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "env-model")
    monkeypatch.setenv("OPENROUTER_BASE_URL", "https://env.example.com/")
    instance = LLMClient()
    assert instance.api_key == "env-key"
    assert instance.model == "env-model"
    assert instance.base_url == "https://env.example.com"


def test_client_default_model(monkeypatch):
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    instance = LLMClient(api_key="key")
    assert instance.model == "nvidia/nemotron-3.5-lightning:free"


def test_missing_api_key(client):
    client.api_key = None
    with pytest.raises(LLMClientError, match="OPENROUTER_API_KEY is missing"):
        client._send_request({}, 100)


def test_send_request_success(client):
    response_data = {"choices": [{"message": {"content": "Hello"}}]}
    mock_response = Mock()
    mock_response.read.return_value = json.dumps(response_data).encode()

    with patch("urllib.request.urlopen", return_value=mock_response):
        mock_response.__enter__ = Mock(return_value=mock_response)
        mock_response.__exit__ = Mock(return_value=False)
        result = client._send_request({"model": "test"}, 100)

    assert result == response_data


@pytest.mark.parametrize("status", [400, 401, 403, 404])
def test_http_non_transient_error(client, status):
    error = urllib.error.HTTPError(
        "https://example.com",
        status,
        "error",
        {},
        None,
    )
    error.read = lambda: b"bad request"

    with patch("urllib.request.urlopen", side_effect=error):
        with pytest.raises(LLMClientError, match=f"HTTP {status}"):
            client._send_request({}, 100)


@pytest.mark.parametrize("status", [429, 500, 502, 503])
def test_http_transient_error(client, status):
    error = urllib.error.HTTPError(
        "https://example.com",
        status,
        "error",
        {},
        None,
    )
    error.read = lambda: b"temporary error"

    with patch("urllib.request.urlopen", side_effect=error):
        with pytest.raises(TransientLLMError, match=f"HTTP {status}"):
            client._send_request({}, 100)


def test_url_error(client):
    error = urllib.error.URLError("connection failed")
    with patch("urllib.request.urlopen", side_effect=error):
        with pytest.raises(TransientLLMError, match="Could not connect"):
            client._send_request({}, 100)


def test_timeout_error(client):
    with patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")):
        with pytest.raises(TransientLLMError, match="LLM request failed"):
            client._send_request({}, 100)


def test_invalid_json_response(client):
    mock_response = Mock()
    mock_response.read.return_value = b"not-json"
    mock_response.__enter__ = Mock(return_value=mock_response)
    mock_response.__exit__ = Mock(return_value=False)

    with patch("urllib.request.urlopen", return_value=mock_response):
        with pytest.raises(TransientLLMError, match="LLM request failed"):
            client._send_request({}, 100)


def test_chat_rejects_invalid_messages(client):
    for messages in ([], None, "hello", {}):
        with pytest.raises(ValueError, match="non-empty list"):
            client.chat(messages)


def test_chat_success_with_usage(client):
    response = {
        "choices": [{"message": {"content": "Hello there"}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 3},
    }

    with patch.object(client, "_send_request", return_value=response):
        with patch("app.services.llm_client.retry_call", side_effect=lambda fn, *a, **kw: fn(*a)):
            with patch.object(client.cost_tracker, "record_usage") as record:
                answer = client.chat([{"role": "user", "content": "Hi"}])
    assert answer == "Hello there"
    record.assert_called_once()


def test_chat_uses_fallback_token_counts(client):
    response = {"choices": [{"message": {"content": "Hello"}}]}

    with patch.object(client, "_send_request", return_value=response):
        with patch("app.services.llm_client.retry_call", side_effect=lambda fn, *a, **kw: fn(*a)):
            with patch.object(client.cost_tracker, "record_usage") as record:
                assert client.chat([{"role": "user", "content": "Hi"}]) == "Hello"
    record.assert_called_once()


@pytest.mark.parametrize(
    "response",
    [
        {},
        {"choices": []},
        {"choices": [{}]},
        {"choices": [{"message": {}}]},
        {"choices": None},
    ],
)
def test_chat_invalid_provider_response(client, response):
    with patch("app.services.llm_client.retry_call", return_value=response):
        with pytest.raises(LLMClientError, match="Unexpected response format"):
            client.chat([{"role": "user", "content": "Hi"}])


def test_chat_stringifies_non_string_answer(client):
    response = {"choices": [{"message": {"content": 123}}]}
    with patch("app.services.llm_client.retry_call", return_value=response):
        with patch.object(client.cost_tracker, "record_usage"):
            assert client.chat([{"role": "user", "content": "Hi"}]) == "123"


def test_chat_custom_model(client):
    response = {"choices": [{"message": {"content": "ok"}}]}
    with patch("app.services.llm_client.retry_call", return_value=response) as retry:
        with patch.object(client.cost_tracker, "record_usage"):
            client.chat([{"role": "user", "content": "Hi"}], model="custom-model")
    assert retry.call_args.args[1]["model"] == "custom-model"


def test_complete_with_system_prompt(client):
    with patch.object(client, "chat", return_value="answer") as chat:
        result = client.complete("question", system_prompt="system")
    assert result == "answer"
    messages = chat.call_args.kwargs["messages"]
    assert messages[0] == {"role": "system", "content": "system"}
    assert messages[1] == {"role": "user", "content": "question"}


def test_complete_without_system_prompt(client):
    with patch.object(client, "chat", return_value="answer") as chat:
        result = client.complete("question")
    assert result == "answer"
    assert chat.call_args.kwargs["messages"] == [
        {"role": "user", "content": "question"}
    ]


def test_generate_alias(client):
    with patch.object(client, "complete", return_value="generated") as complete:
        assert client.generate("prompt", temperature=0.5) == "generated"
    complete.assert_called_once()


def test_get_llm_client_singleton():
    import app.services.llm_client as module
    module._default_client = None
    first = get_llm_client()
    second = get_llm_client()
    assert first is second
    module._default_client = None


def test_chat_completion_helper():
    with patch("app.services.llm_client.get_llm_client") as getter:
        getter.return_value.chat.return_value = "chat answer"
        assert chat_completion([{"role": "user", "content": "Hi"}]) == "chat answer"


def test_generate_completion_helper():
    with patch("app.services.llm_client.get_llm_client") as getter:
        getter.return_value.complete.return_value = "generated"
        assert generate_completion("prompt") == "generated"
