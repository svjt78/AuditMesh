import json
import os
from fastapi import APIRouter, HTTPException

from app.config import settings
from app.services.trace_service import get_trace

router = APIRouter(tags=["runs"])

RUNS_DIR = os.path.join(settings.DATA_DIR, "runs")


@router.get("/{run_id}/trace")
def get_run_trace(run_id: str):
    """Get the full trace for a run."""
    run_dir = os.path.join(RUNS_DIR, run_id)
    if not os.path.exists(run_dir):
        raise HTTPException(status_code=404, detail="Run not found")

    trace = get_trace(run_id, RUNS_DIR)

    # Load additional artifacts
    result = {"run_id": run_id, "trace": trace}

    for artifact in ["predictions.json", "shap_summary.json", "monitoring_snapshot.json", "inputs.json"]:
        path = os.path.join(run_dir, artifact)
        if os.path.exists(path):
            with open(path) as f:
                result[artifact.replace(".json", "")] = json.load(f)

    return result


@router.get("")
def list_runs():
    """List all runs."""
    if not os.path.exists(RUNS_DIR):
        return []

    runs = []
    for run_id in sorted(os.listdir(RUNS_DIR), reverse=True):
        run_dir = os.path.join(RUNS_DIR, run_id)
        if not os.path.isdir(run_dir):
            continue
        pred_path = os.path.join(run_dir, "predictions.json")
        if os.path.exists(pred_path):
            with open(pred_path) as f:
                pred = json.load(f)
            runs.append({
                "run_id": run_id,
                "case_id": pred.get("case_id"),
                "model_version_id": pred.get("model_version_id"),
                "predicted_at": pred.get("predicted_at"),
            })
        else:
            runs.append({"run_id": run_id})

    return runs
