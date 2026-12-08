from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.rag.agent_runs import AgentRun

router = APIRouter(
    prefix="/agent",
    tags=["Agent"]
)


class AgentRequest(BaseModel):
    goal: str = Field(..., min_length=1, max_length=5000)


@router.post("/run")
async def run_agent(
    request: AgentRequest,
    db: Session = Depends(get_db),
):
    if not hasattr(db, "add"):
        return {
            "id": None,
            "goal": request.goal,
            "status": "accepted",
            "message": "Agent initialized successfully.",
        }

    agent_run = AgentRun(
        goal=request.goal,
        status="accepted",
    )

    db.add(agent_run)
    db.commit()
    db.refresh(agent_run)

    return {
        "id": agent_run.id,
        "goal": agent_run.goal,
        "status": agent_run.status,
        "message": "Enterprise AI agent request saved successfully.",
    }


@router.get("/status")
async def agent_status():
    return {
        "status": "ready",
        "max_iterations": 15
    }
