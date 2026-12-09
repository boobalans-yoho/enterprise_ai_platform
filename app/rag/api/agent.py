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
from app.agent.tools.email import draft_email


router = APIRouter(prefix="/agent", tags=["Agent"])


class AgentRequest(BaseModel):
    goal: str = Field(..., min_length=1, max_length=5000)


class EmailDraftRequest(BaseModel):
    recipient: str = Field(..., min_length=5, max_length=254)
    subject: str = Field(..., min_length=1, max_length=300)
    message: str = Field(..., min_length=1, max_length=5000)


def get_approval_agent(request: Request):
    if not hasattr(request.app.state, "approval_agent"):
        agent = AIAgent()
        agent.register_tool(
            "draft_email",
            draft_email,
            requires_approval=True,
        )
        request.app.state.approval_agent = agent

    return request.app.state.approval_agent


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
        db.execute(text(
            "ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS result TEXT"
        ))
        db.commit()

        agent_run = AgentRun(goal=goal, status="running")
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
                    "Use the Email Draft Approval section for email drafts."
                ),
                "planned_tool": plan.get("selected_tool"),
            }
            save_result(db, agent_run, result)
            return {"id": agent_run.id, "goal": goal, **result}

        pipeline = request.app.state.rag_pipeline

        def knowledge_search(query: str):
            retrieved_chunks = pipeline.search(query=query, top_k=5)
            return generate_answer(
                query=query,
                retrieved_chunks=retrieved_chunks,
            )

        agent = AIAgent(tools={"knowledge": knowledge_search})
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
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {str(exc)}",
        ) from exc


@router.post("/email-draft/request")
async def request_email_draft(
    body: EmailDraftRequest,
    request: Request,
):
    agent = get_approval_agent(request)

    result = agent.run(
        task=f"Create an email draft for {body.recipient}",
        tool_name="draft_email",
        tool_input={
            "recipient": str(body.recipient),
            "subject": body.subject,
            "message": body.message,
        },
    )
    return result


@router.get("/approvals/pending")
async def pending_approvals(request: Request):
    agent = get_approval_agent(request)
    return {"pending": agent.get_pending_actions()}


@router.post("/approvals/{action_id}/approve")
async def approve_action(action_id: str, request: Request):
    agent = get_approval_agent(request)
    try:
        return agent.approve(action_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Pending action not found")


@router.post("/approvals/{action_id}/reject")
async def reject_action(action_id: str, request: Request):
    agent = get_approval_agent(request)
    try:
        return agent.reject(action_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Pending action not found")


@router.get("/runs/{run_id}")
async def get_agent_run(
    run_id: int,
    db: Session = Depends(get_db),
):
    agent_run = db.query(AgentRun).filter(AgentRun.id == run_id).first()

    if not agent_run:
        raise HTTPException(status_code=404, detail="Agent run not found.")

    try:
        result = json.loads(agent_run.result) if agent_run.result else None
    except (TypeError, ValueError):
        result = agent_run.result

    return {
        "id": agent_run.id,
        "goal": agent_run.goal,
        "status": agent_run.status,
        "result": result,
        "created_at": (
            agent_run.created_at.isoformat()
            if agent_run.created_at else None
        ),
    }


@router.get("/status")
async def agent_status():
    return {
        "status": "ready",
        "max_iterations": 15,
        "available_tools": ["knowledge", "draft_email"],
    }

