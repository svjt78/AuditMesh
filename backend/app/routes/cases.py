import os
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.models.schemas import CaseCreateRequest, CaseCreateResponse, RunResponse
from app.services.inference_service import score_case
from app.storage import json_storage

router = APIRouter(tags=["cases"])

CASES_FILE = os.path.join(settings.DATA_DIR, "cases", "cases.json")


@router.post("", response_model=CaseCreateResponse)
def create_case(req: CaseCreateRequest):
    """Create a new case for scoring."""
    case_id = f"case-{uuid.uuid4().hex[:12]}"
    created_at = datetime.now(timezone.utc).isoformat()
    entry = {
        "case_id": case_id,
        "features": req.features,
        "created_at": created_at,
        "status": "created",
    }
    json_storage.create_item(CASES_FILE, entry)
    return CaseCreateResponse(case_id=case_id, created_at=created_at)


@router.post("/{case_id}/run", response_model=RunResponse)
def run_case(case_id: str):
    """Score a case using the active model."""
    case = json_storage.find_by_id(CASES_FILE, "case_id", case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    try:
        result = score_case(case_id, case["features"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scoring failed: {str(e)}")

    json_storage.update_item(
        CASES_FILE,
        "case_id",
        case_id,
        {
            "status": "scored",
            "run_id": result["run_id"],
            "scored_at": datetime.now(timezone.utc).isoformat(),
        },
    )

    return RunResponse(
        run_id=result["run_id"],
        case_id=case_id,
        model_version_id=result["model_version_id"],
        prediction=result["prediction"],
        shap_top_features=result.get("shap_top_features", []),
        trace_path=result["trace_path"],
    )


@router.get("")
def list_cases():
    """List all cases."""
    return json_storage.find_all(CASES_FILE)
