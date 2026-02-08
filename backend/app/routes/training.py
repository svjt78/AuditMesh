from fastapi import APIRouter, HTTPException

from app.models.schemas import TrainJobRequest, TrainJobResponse
from app.services.training_service import train_model

router = APIRouter(tags=["training"])


@router.post("/jobs", response_model=TrainJobResponse)
def create_training_job(req: TrainJobRequest):
    """Train a model on the specified dataset."""
    try:
        entry = train_model(
            dataset_version_id=req.dataset_version_id,
            model_name=req.model_name,
            model_type=req.model_type,
            hyperparameters=req.hyperparameters,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")

    return TrainJobResponse(
        model_version_id=entry["model_version_id"],
        model_name=entry["name"],
        model_type=entry["model_type"],
        dataset_version_id=entry["dataset_version_id"],
        metrics=entry["metrics_summary"],
        artifact_path=entry["artifact_path"],
        status=entry["status"],
    )
