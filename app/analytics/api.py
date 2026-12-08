from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.analytics.events import SearchEvent
from app.rag.documents import Document
from app.rag.conversation import ConversationMessage
from app.rag.agent_runs import AgentRun

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
async def analytics_overview(db: Session = Depends(get_db)):
    today = datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=6)
    dates = [
        (first_day + timedelta(days=offset)).isoformat()
        for offset in range(7)
    ]

    document_total = db.query(Document).count()
    indexed_documents = db.query(Document).filter(
        Document.status == "indexed"
    ).count()

    document_types = db.query(
        Document.file_type, func.count(Document.id)
    ).group_by(Document.file_type).all()

    document_distribution = [
        {"label": str(file_type or "other").upper(), "value": count}
        for file_type, count in document_types
    ]

    search_total = db.query(SearchEvent).count()
    search_daily_rows = db.query(
        func.date(SearchEvent.created_at), func.count(SearchEvent.id)
    ).group_by(func.date(SearchEvent.created_at)).all()
    search_daily_map = {
        str(day): count for day, count in search_daily_rows
    }
    search_daily = [
        {"date": day, "count": search_daily_map.get(day, 0)}
        for day in dates
    ]
    recent_searches = sum(item["count"] for item in search_daily)
    earlier_searches = max(0, search_total - recent_searches)

    user_questions = db.query(ConversationMessage).filter(
        ConversationMessage.role == "user"
    ).count()
    assistant_replies = db.query(ConversationMessage).filter(
        ConversationMessage.role == "assistant"
    ).count()
    conversation_count = db.query(
        func.count(func.distinct(ConversationMessage.conversation_id))
    ).filter(ConversationMessage.role == "user").scalar() or 0

    assistant_daily_rows = db.query(
        func.date(ConversationMessage.created_at),
        func.count(ConversationMessage.id),
    ).filter(
        ConversationMessage.role == "user"
    ).group_by(func.date(ConversationMessage.created_at)).all()
    assistant_daily_map = {
        str(day): count for day, count in assistant_daily_rows
    }
    assistant_daily = [
        {"date": day, "count": assistant_daily_map.get(day, 0)}
        for day in dates
    ]

    agent_total = db.query(AgentRun).count()
    agent_status_rows = db.query(
        AgentRun.status, func.count(AgentRun.id)
    ).group_by(AgentRun.status).all()
    agent_statuses = [
        {"label": str(status or "unknown").replace("_", " ").title(),
         "value": count}
        for status, count in agent_status_rows
    ]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "documents": {
            "total": document_total,
            "indexed": indexed_documents,
            "other": max(0, document_total - indexed_documents),
            "by_type": document_distribution,
        },
        "search": {
            "total": search_total,
            "last_7_days": recent_searches,
            "earlier": earlier_searches,
            "daily": search_daily,
        },
        "assistant": {
            "questions": user_questions,
            "replies": assistant_replies,
            "conversations": conversation_count,
            "daily": assistant_daily,
        },
        "agent": {
            "total": agent_total,
            "by_status": agent_statuses,
        },
    }
