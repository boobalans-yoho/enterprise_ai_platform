from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String, Text

from app.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String(255), nullable=False)
    stored_name = Column(String(255), unique=True, nullable=False)
    file_type = Column(String(20), nullable=False)
    file_path = Column(Text, nullable=False)
    status = Column(String(30), nullable=False, default="uploaded")
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
