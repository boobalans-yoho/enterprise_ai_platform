from fastapi import APIRouter, Query, Request, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.analytics.events import SearchEvent

router = APIRouter(
    prefix="/search",
    tags=["Search"]
)


@router.get("/")
async def search_documents(
    query: str = Query(..., min_length=2),
    top_k: int = Query(5, ge=1, le=20),
    request: Request = None,
    db: Session = Depends(get_db),
):
    if request is None:
        return {
            "query": query,
            "total_results": 0,
            "results": [],
            "message": "Search service initialized successfully.",
        }

    pipeline = request.app.state.rag_pipeline

    try:
        results = pipeline.search(query=query, top_k=top_k)

        try:
            db.add(SearchEvent())
            db.commit()
        except Exception:
            db.rollback()

        return {
            "query": query,
            "total_results": len(results),
            "results": results,
        }

    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
