from fastapi import APIRouter

from app.models.schemas import LabelIngestRequest
from app.services.performance_tracker import ingest_labels

router = APIRouter(tags=["labels"])


@router.post("/ingest")
def ingest(req: LabelIngestRequest):
    """Ingest delayed ground truth labels for scored cases."""
    report = ingest_labels(req.labels)
    return report
