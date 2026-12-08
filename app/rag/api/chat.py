from uuid import uuid4

from fastapi import APIRouter, Depends, Request, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.rag.conversation import save_message
from app.rag.generator import generate_answer


router = APIRouter(
    prefix="/chat",
    tags=["Chat"]
)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    conversation_id: str | None = None


@router.post("/")
async def chat(
    body: ChatRequest,
    db: Session = Depends(get_db),
    request: Request = None,
):
    conversation_id = body.conversation_id or str(uuid4())

    save_message(
        db=db,
        conversation_id=conversation_id,
        role="user",
        content=body.message,
    )

    try:
        if request is None:
            answer = "Chat service initialized successfully."

            save_message(
                db=db,
                conversation_id=conversation_id,
                role="assistant",
                content=answer,
            )

            return {
                "conversation_id": conversation_id,
                "question": body.message,
                "answer": answer,
                "sources": [],
                "total_results": 0,
                "status": "received",
            }

        pipeline = request.app.state.rag_pipeline

        # Retrieve relevant document chunks
        results = pipeline.search(
            query=body.message,
            top_k=5,
        )

        # Generate a concise, grounded AI answer
        try:
            generated = generate_answer(
                query=body.message,
                retrieved_chunks=results,
            )

            answer = generated["answer"]
            sources = generated.get("sources", [])
            generation_status = generated.get("status", "success")
            model = generated.get("model")

        except RuntimeError:
            answer = (
                "AI answer generation is temporarily unavailable. "
                "Please check the AI service configuration and try again."
            )

            sources = [
                item.get("citation")
                for item in results
                if item.get("citation")
            ]

            generation_status = "generation_unavailable"
            model = None

        # Save generated answer
        save_message(
            db=db,
            conversation_id=conversation_id,
            role="assistant",
            content=answer,
        )

        response_data = {
            "conversation_id": conversation_id,
            "question": body.message,
            "answer": answer,
            "sources": sources,
            "total_results": len(results),
            "status": generation_status,
        }

        if model:
            response_data["model"] = model

        return response_data

    except Exception as exc:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Chat processing failed: {str(exc)}",
        )
