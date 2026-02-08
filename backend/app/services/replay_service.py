import json
import os
from typing import Any, Dict

from app.config import settings
from app.services.inference_service import score_case
from app.services.audit_service import log_event
from app.storage import hashing

RUNS_DIR = os.path.join(settings.DATA_DIR, "runs")


def replay_run(run_id: str) -> Dict[str, Any]:
    """Replay a run using the stored replay manifest."""
    run_dir = os.path.join(RUNS_DIR, run_id)
    manifest_path = os.path.join(run_dir, "replay_manifest.json")

    if not os.path.exists(manifest_path):
        raise FileNotFoundError(f"Replay manifest not found for run {run_id}")

    with open(manifest_path) as f:
        manifest = json.load(f)

    # Extract original inputs
    input_snapshot = manifest.get("input_snapshot", {})
    case_id = input_snapshot.get("case_id", f"replay-{run_id}")
    features = input_snapshot.get("features", {})

    if not features:
        raise ValueError("No features found in replay manifest")

    # Verify input hash
    pinned_hash = manifest.get("pinned_input_hash")
    current_hash = hashing.hash_dict(input_snapshot)
    if pinned_hash and current_hash != pinned_hash:
        raise ValueError("Input integrity check failed for replay")

    # Re-score using pinned model
    pinned_model_id = manifest.get("pinned_model_version_id")
    artifact_path = manifest.get("model_artifact_path")
    replay_result = score_case(
        case_id=f"replay-{case_id}",
        raw_features=features,
        model_version_id_override=pinned_model_id,
        bypass_runtime_gates=True,
        force_artifact_path=artifact_path,
    )

    # Compare predictions
    expected = manifest.get("expected_prediction", {})
    replayed = replay_result.get("prediction", {})

    # Determine if predictions match
    match = _predictions_match(expected, replayed)

    # Audit log
    log_event(
        actor="system",
        action="run.replayed",
        resource_type="run",
        resource_id=run_id,
        details={
            "replay_run_id": replay_result["run_id"],
            "match": match,
        },
    )

    return {
        "replayed": True,
        "match": match,
        "original_run_id": run_id,
        "replay_run_id": replay_result["run_id"],
        "original_prediction": expected,
        "replayed_prediction": replayed,
    }


def _predictions_match(expected: dict, replayed: dict) -> bool:
    """Compare two predictions for equality."""
    if "class" in expected and "class" in replayed:
        return expected["class"] == replayed["class"]
    if "value" in expected and "value" in replayed:
        # Allow small floating point tolerance
        return abs(expected["value"] - replayed["value"]) < 0.01
    return expected == replayed
