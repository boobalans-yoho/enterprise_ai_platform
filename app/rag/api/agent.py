import json

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.rag.agent_runs import AgentRun
from app.rag.generator import generate_answer
from app.agent.core import AIAgent
from app.agent.planner import AgentPlanner


router = APIRouter(prefix="/agent", tags=["Agent"])


class AgentRequest(BaseModel):
    goal: str = Field(..., min_length=1, max_length=5000)


def save_result(db: Session, agent_run: AgentRun, result: dict):
    agent_run.status = result.get("status", "failed")
    agent_run.result = json.dumps(result, ensure_ascii=False, default=str)
    db.commit()
    db.refresh(agent_run)


@router.post("/run")
async def run_agent(
    body: AgentRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    goal = body.goal.strip()

    try:
        # Add the result column safely for existing PostgreSQL databases.
        db.execute(
            text(
                "ALTER TABLE agent_runs "
                "ADD COLUMN IF NOT EXISTS result TEXT"
            )
        )
        db.commit()

        agent_run = AgentRun(
            goal=goal,
            status="running",
        )
        db.add(agent_run)
        db.commit()
        db.refresh(agent_run)

        planner = AgentPlanner(
            tool_descriptions={
                "knowledge": "Search enterprise documents and generate grounded answers."
            }
        )
        plan = planner.plan(goal)

        if plan.get("selected_tool") != "knowledge":
            result = {
                "status": "needs_clarification",
                "message": (
                    "This version supports read-only knowledge searches. "
                    "Please mention documents, knowledge base, or search "
                    "in your goal."
                ),
                "planned_tool": plan.get("selected_tool"),
            }
            save_result(db, agent_run, result)

            return {
                "id": agent_run.id,
                "goal": goal,
                **result,
            }

        pipeline = request.app.state.rag_pipeline

        def knowledge_search(query: str):
            retrieved_chunks = pipeline.search(
                query=query,
                top_k=5,
            )
            return generate_answer(
                query=query,
                retrieved_chunks=retrieved_chunks,
            )

        agent = AIAgent(
            tools={
                "knowledge": knowledge_search,
            }
        )

        result = agent.run(
            task=goal,
            tool_name="knowledge",
            tool_input={"query": goal},
        )

        save_result(db, agent_run, result)

        return {
            "id": agent_run.id,
            "goal": goal,
            "planned_tool": "knowledge",
            **result,
        }

    except Exception as exc:
        db.rollback()

        if "agent_run" in locals():
            try:
                agent_run.status = "failed"
                agent_run.result = json.dumps(
                    {"status": "failed", "error": str(exc)},
                    ensure_ascii=False,
                )
                db.add(agent_run)
                db.commit()
            except Exception:
                db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {str(exc)}",
        ) from exc


@router.get("/runs/{run_id}")
async def get_agent_run(
    run_id: int,
    db: Session = Depends(get_db),
):
    agent_run = db.query(AgentRun).filter(
        AgentRun.id == run_id
    ).first()

    if not agent_run:
        raise HTTPException(
            status_code=404,
            detail="Agent run not found.",
        )

    try:
        result = (
            json.loads(agent_run.result)
            if agent_run.result
            else None
        )
    except (TypeError, ValueError):
        result = agent_run.result

    return {
        "id": agent_run.id,
        "goal": agent_run.goal,
        "status": agent_run.status,
        "result": result,
        "created_at": (
            agent_run.created_at.isoformat()
            if agent_run.created_at
            else None
        ),
    }


@router.get("/status")
async def agent_status():
    return {
        "status": "ready",
        "max_iterations": 15,
        "available_tools": ["knowledge"],
    }
