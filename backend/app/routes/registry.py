from fastapi import APIRouter, HTTPException

from app.models.schemas import DatasetGenerateRequest, DatasetGenerateResponse
from app.services import dataset_service
from app.services import evidence_service

router = APIRouter(tags=["registry"])


@router.post("/datasets/generate", response_model=DatasetGenerateResponse)
def generate_dataset(req: DatasetGenerateRequest):
    """Generate a synthetic dataset and register it."""
    entry = dataset_service.generate_dataset(
        name=req.name,
        n_train=req.n_train,
        n_eval=req.n_eval,
        seed=req.seed,
    )
    return DatasetGenerateResponse(
        dataset_version_id=entry["dataset_version_id"],
        name=entry["name"],
        version=entry["version"],
        record_count=entry["record_count"],
        eval_count=entry["eval_count"],
        feature_count=entry["feature_count"],
        path=entry["path"],
    )


@router.get("/datasets")
def list_datasets():
    """List all registered datasets."""
    return dataset_service.get_datasets()


@router.get("/datasets/{dataset_version_id}")
def get_dataset(dataset_version_id: str):
    """Get a single dataset."""
    entry = dataset_service.get_dataset(dataset_version_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return entry


@router.get("/datasets/{dataset_version_id}/schema")
def get_dataset_schema(dataset_version_id: str):
    """Get the schema for a dataset."""
    schema = dataset_service.get_dataset_schema(dataset_version_id)
    if not schema:
        raise HTTPException(status_code=404, detail="Schema not found")
    return schema


@router.get("/evidence-templates")
def list_evidence_templates():
    """List all evidence templates."""
    return evidence_service.get_evidence_templates()


@router.get("/evidence-templates/{template_id}")
def get_evidence_template(template_id: str):
    """Get a single evidence template."""
    template = evidence_service.get_evidence_template(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Evidence template not found")
    return template
