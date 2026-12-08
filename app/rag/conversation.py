
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    String,
    Text,
    select,
)
from sqlalchemy.orm import Session

from app.database import Base


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(String(100), index=True, nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


def save_message(
    db: Session,
    conversation_id: str,
    role: str,
    content: str,
) -> ConversationMessage:
    """Save a user or assistant message."""

    if not conversation_id.strip():
        raise ValueError("Conversation ID cannot be empty.")

    if role not in ("user", "assistant", "system"):
        raise ValueError("Role must be user, assistant, or system.")

    if not content.strip():
        raise ValueError("Message content cannot be empty.")

    message = ConversationMessage(
        conversation_id=conversation_id,
        role=role,
        content=content,
    )

    db.add(message)
    db.commit()
    db.refresh(message)

    return message


def get_conversation_history(
    db: Session,
    conversation_id: str,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Retrieve the latest messages in chronological order."""

    if limit <= 0:
        raise ValueError("Limit must be greater than zero.")

    statement = (
        select(ConversationMessage)
        .where(
            ConversationMessage.conversation_id == conversation_id
        )
        .order_by(ConversationMessage.created_at.desc())
        .limit(limit)
    )

    messages = db.execute(statement).scalars().all()

    messages.reverse()

    return [
        {
            "role": message.role,
            "content": message.content,
            "created_at": message.created_at.isoformat(),
        }
        for message in messages
    ]


def clear_conversation(
    db: Session,
    conversation_id: str,
) -> int:
    """Delete all messages belonging to a conversation."""

    statement = select(ConversationMessage).where(
        ConversationMessage.conversation_id == conversation_id
    )

    messages = db.execute(statement).scalars().all()

    count = len(messages)

    for message in messages:
        db.delete(message)

    db.commit()

    return count
