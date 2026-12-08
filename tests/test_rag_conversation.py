import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.rag.conversation import (
    ConversationMessage,
    save_message,
    get_conversation_history,
    clear_conversation,
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    session = TestingSession()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_save_user_message(db):
    message = save_message(db, "conv-1", "user", "Hello")

    assert message.id is not None
    assert message.conversation_id == "conv-1"
    assert message.role == "user"
    assert message.content == "Hello"


@pytest.mark.parametrize("role", ["user", "assistant", "system"])
def test_save_valid_roles(db, role):
    message = save_message(db, "conv-1", role, "Test")
    assert message.role == role


def test_save_message_empty_conversation_id(db):
    with pytest.raises(ValueError, match="Conversation ID cannot be empty"):
        save_message(db, "", "user", "Hello")


def test_save_message_whitespace_conversation_id(db):
    with pytest.raises(ValueError, match="Conversation ID cannot be empty"):
        save_message(db, "   ", "user", "Hello")


@pytest.mark.parametrize("role", ["admin", "bot", "", None])
def test_save_message_invalid_role(db, role):
    with pytest.raises(ValueError, match="Role must be user, assistant, or system"):
        save_message(db, "conv-1", role, "Hello")


@pytest.mark.parametrize("content", ["", "   ", "\n\t"])
def test_save_message_empty_content(db, content):
    with pytest.raises(ValueError, match="Message content cannot be empty"):
        save_message(db, "conv-1", "user", content)


def test_save_message_sets_created_at(db):
    message = save_message(db, "conv-1", "user", "Hello")
    assert message.created_at is not None


def test_get_empty_conversation_history(db):
    assert get_conversation_history(db, "missing") == []


def test_get_conversation_history(db):
    save_message(db, "conv-1", "user", "First")
    save_message(db, "conv-1", "assistant", "Second")

    history = get_conversation_history(db, "conv-1")

    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "First"
    assert history[1]["role"] == "assistant"
    assert history[1]["content"] == "Second"
    assert "created_at" in history[0]


def test_get_history_respects_limit(db):
    for content in ["First", "Second", "Third"]:
        save_message(db, "conv-1", "user", content)

    history = get_conversation_history(db, "conv-1", limit=2)

    assert len(history) == 2
    assert [item["content"] for item in history] == ["Second", "Third"]


@pytest.mark.parametrize("limit", [0, -1, -10])
def test_get_history_invalid_limit(db, limit):
    with pytest.raises(ValueError, match="Limit must be greater than zero"):
        get_conversation_history(db, "conv-1", limit=limit)


def test_history_isolated_by_conversation_id(db):
    save_message(db, "conv-1", "user", "One")
    save_message(db, "conv-2", "user", "Two")

    history = get_conversation_history(db, "conv-1")

    assert len(history) == 1
    assert history[0]["content"] == "One"


def test_clear_conversation_deletes_messages(db):
    save_message(db, "conv-1", "user", "First")
    save_message(db, "conv-1", "assistant", "Second")

    count = clear_conversation(db, "conv-1")

    assert count == 2
    assert get_conversation_history(db, "conv-1") == []


def test_clear_empty_conversation(db):
    assert clear_conversation(db, "missing") == 0


def test_clear_only_selected_conversation(db):
    save_message(db, "conv-1", "user", "First")
    save_message(db, "conv-2", "user", "Keep this")

    assert clear_conversation(db, "conv-1") == 1

    history = get_conversation_history(db, "conv-2")
    assert len(history) == 1
    assert history[0]["content"] == "Keep this"
