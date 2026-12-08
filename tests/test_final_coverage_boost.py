import importlib
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.services.token_counter import (
    TokenCounter,
    count_tokens,
    estimate_tokens,
)


# ---------------- TOKEN COUNTER ----------------

def test_token_counter_rejects_zero_chars_per_token():
    with pytest.raises(ValueError, match="must be positive"):
        TokenCounter(0)


def test_token_counter_rejects_negative_chars_per_token():
    with pytest.raises(ValueError):
        TokenCounter(-1)


def test_count_text_empty_string():
    assert TokenCounter().count_text("") == 0


def test_count_text_whitespace_only():
    assert TokenCounter().count_text("   \n\t ") == 0


def test_count_text_counts_words_and_punctuation():
    counter = TokenCounter()
    assert counter.count_text("Hello, world!") >= 4


def test_count_text_uses_character_estimate():
    counter = TokenCounter(chars_per_token=1)
    assert counter.count_text("hello") == 5


def test_count_text_uses_minimum_piece_count():
    counter = TokenCounter(chars_per_token=100)
    assert counter.count_text("one two three") == 3


def test_count_messages_with_role_and_content():
    counter = TokenCounter()
    messages = [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi there"},
    ]
    assert counter.count_messages(messages) > 8


def test_count_messages_handles_missing_fields():
    counter = TokenCounter()
    assert counter.count_messages([{}, {"content": "Hello"}]) > 0


def test_count_empty_messages():
    assert TokenCounter().count_messages([]) == 0


def test_count_accepts_string():
    assert TokenCounter().count("Hello") == TokenCounter().count_text("Hello")


def test_count_accepts_message_list():
    counter = TokenCounter()
    messages = [{"role": "user", "content": "Hello"}]
    assert counter.count(messages) == counter.count_messages(messages)


def test_count_accepts_other_values():
    counter = TokenCounter()
    assert counter.count(123) == counter.count_text("123")


def test_count_tokens_helper():
    assert count_tokens("Hello world") > 0


def test_estimate_tokens_compatibility_alias():
    assert estimate_tokens("Hello world") == count_tokens("Hello world")


# ---------------- DATABASE ----------------

def test_get_db_closes_session(monkeypatch):
    database_module = importlib.import_module("app.database")
    fake_db = MagicMock()
    monkeypatch.setattr(database_module, "SessionLocal", lambda: fake_db)

    generator = database_module.get_db()
    assert next(generator) is fake_db

    with pytest.raises(StopIteration):
        next(generator)

    fake_db.close.assert_called_once()


def test_database_connection_returns_database_name(monkeypatch):
    database_module = importlib.import_module("app.database")
    fake_result = MagicMock()
    fake_result.scalar.return_value = "test_database"

    fake_connection = MagicMock()
    fake_connection.execute.return_value = fake_result

    fake_engine = MagicMock()
    fake_engine.connect.return_value.__enter__.return_value = fake_connection

    monkeypatch.setattr(database_module, "engine", fake_engine)

    assert database_module.test_database_connection() == "test_database"
    fake_connection.execute.assert_called_once()


def test_init_db_calls_create_all(monkeypatch):
    database_module = importlib.import_module("app.database")
    create_all = MagicMock()

    monkeypatch.setattr(database_module.Base.metadata, "create_all", create_all)
    fake_engine = MagicMock()
    monkeypatch.setattr(database_module, "engine", fake_engine)

    database_module.init_db()

    create_all.assert_called_once_with(bind=fake_engine)


# ---------------- API KEY DEPENDENCY ----------------

def test_verify_api_key_success(monkeypatch):
    dependencies = importlib.import_module("app.dependencies")
    monkeypatch.setattr(dependencies.settings, "API_KEY", "test-secret")

    assert dependencies.verify_api_key("test-secret") is True


@pytest.mark.parametrize("api_key", [None, "", "wrong-key"])
def test_verify_api_key_rejects_invalid_key(monkeypatch, api_key):
    dependencies = importlib.import_module("app.dependencies")
    monkeypatch.setattr(dependencies.settings, "API_KEY", "test-secret")

    with pytest.raises(HTTPException) as exc:
        dependencies.verify_api_key(api_key)

    assert exc.value.status_code == 401
    assert exc.value.detail == "Invalid or missing API key"


# ---------------- AGENT COMPATIBILITY EXPORTS ----------------

def test_agent_compatibility_exports():
    agent_module = importlib.import_module("app.agent.agent")
    from app.agent.core import AIAgent, Agent

    assert agent_module.AIAgent is AIAgent
    assert agent_module.Agent is Agent
    assert "AIAgent" in agent_module.__all__
    assert "Agent" in agent_module.__all__
