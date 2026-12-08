from fastapi import APIRouter, Query, Request, HTTPException

router = APIRouter(
    prefix="/search",
    tags=["Search"]
)


@router.get("/")
async def search_documents(
    query: str = Query(..., min_length=2),
    top_k: int = Query(5, ge=1, le=20),
    request: Request = None,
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
        results = pipeline.search(
            query=query,
            top_k=top_k,
        )

        return {
            "query": query,
            "total_results": len(results),
            "results": results,
        }

    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
