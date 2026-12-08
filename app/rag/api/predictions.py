from fastapi import APIRouter

router = APIRouter(
    prefix="/predict",
    tags=["Predictions"]
)


@router.get("/status")
def prediction_status():
    return {
        "status": "ready",
        "message": "Prediction API is ready"
    }