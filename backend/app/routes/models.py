import json
import os
from fastapi import APIRouter, HTTPException

from app.models.schemas import PromotionRequest
from app.services.model_registry import get_models, get_model
from app.services.gate_engine import run_promotion_gates
from app.services.approval_service import create_approval
from app.services.audit_service import log_event

router = APIRouter(tags=["models"])


@router.get("/models")
def list_models(status: str = None, name: str = None):
    """List all registered models."""
    filters = {}
    if status:
        filters["status"] = status
    if name:
        filters["name"] = name
    return get_models(filters=filters if filters else None)


@router.get("/models/{model_version_id}")
def get_model_detail(model_version_id: str):
    """Get a single model with full details."""
    entry = get_model(model_version_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Model not found")

    # Load additional artifacts if available
    artifact_path = entry.get("artifact_path", "")
    for artifact in ["metrics.json", "calibration.json", "fairness.json", "shap_summary.json", "signature.json"]:
        path = os.path.join(artifact_path, artifact)
        if os.path.exists(path):
            with open(path) as f:
                entry[artifact.replace(".json", "")] = json.load(f)

    return entry


@router.post("/models/{model_version_id}/request-promotion")
def request_promotion(model_version_id: str, req: PromotionRequest):
    """Request promotion of a model. Runs gates and creates approval."""
    entry = get_model(model_version_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Model not found")

    # Enforce valid stage transitions
    current_status = entry.get("status")
    valid = (
        (req.target_stage == "staging_approved" and current_status == "draft")
        or (req.target_stage == "prod_approved" and current_status == "staging_approved")
    )
    if not valid:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid promotion from {current_status} to {req.target_stage}",
        )

    # Run promotion gates
    gate_results = run_promotion_gates(model_version_id, req.target_stage)

    all_passed = all(g["passed"] for g in gate_results)

    # Create approval request
    approval = create_approval(
        model_version_id=model_version_id,
        target_stage=req.target_stage,
        requester=req.requester,
        gate_results=gate_results,
    )

    # Log audit event
    log_event(
        actor=req.requester,
        action="model.promotion_requested",
        resource_type="model",
        resource_id=model_version_id,
        details={
            "target_stage": req.target_stage,
            "gates_passed": all_passed,
            "approval_id": approval["approval_id"],
        },
    )

    return {
        "approval_id": approval["approval_id"],
        "model_version_id": model_version_id,
        "target_stage": req.target_stage,
        "gates_passed": all_passed,
        "gate_results": gate_results,
    }
