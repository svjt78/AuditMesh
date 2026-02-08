import json
import os
import uuid
from datetime import datetime, timezone

import numpy as np
from typing import Any, Dict, List

from app.config import settings
from app.storage import jsonl_storage
from app.services.metrics_service import compute_classification_metrics
from app.services.alert_service import evaluate_alert_rules

PERFORMANCE_DIR = os.path.join(settings.DATA_DIR, "monitoring", "performance")
RUNS_DIR = os.path.join(settings.DATA_DIR, "runs")
LABELS_FILE = os.path.join(settings.DATA_DIR, "monitoring", "labels.jsonl")


def ingest_labels(labels: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Ingest delayed ground truth labels and compute performance."""
    # Persist labels
    for label in labels:
        jsonl_storage.append_event(LABELS_FILE, label)

    # Use all stored labels for performance
    all_labels = jsonl_storage.read_events(LABELS_FILE)

    ingested = 0
    matched_predictions = []
    matched_labels = []

    for label_entry in all_labels:
        case_id = label_entry["case_id"]
        actual_label = label_entry["actual_label"]

        # Find the run for this case
        prediction = _find_prediction_for_case(case_id)
        if prediction:
            ingested += 1
            pred = prediction.get("prediction", {})
            if "class" in pred:
                matched_predictions.append(pred["class"])
                matched_labels.append(actual_label)
            elif "probability" in pred:
                matched_predictions.append(1 if pred["probability"] >= 0.5 else 0)
                matched_labels.append(actual_label)

    # Compute performance metrics if we have enough matches
    performance_report = {
        "report_id": f"perf-{uuid.uuid4().hex[:12]}",
        "computed_at": datetime.now(timezone.utc).isoformat(),
        "labels_ingested": ingested,
        "labels_total": len(labels),
        "matched": len(matched_predictions),
    }

    if len(matched_predictions) >= 10:
        y_true = np.array(matched_labels)
        y_pred = np.array(matched_predictions)
        y_pred_proba = y_pred.astype(float)  # Simplified

        try:
            metrics = compute_classification_metrics(y_true, y_pred, y_pred_proba)
            performance_report["metrics"] = metrics
            # Evaluate alert rules for performance metrics
            alerts = evaluate_alert_rules(metrics)
            performance_report["alerts"] = alerts
        except Exception:
            performance_report["metrics"] = {"error": "Insufficient class diversity"}

    # Save report
    os.makedirs(PERFORMANCE_DIR, exist_ok=True)
    report_path = os.path.join(PERFORMANCE_DIR, f"{performance_report['report_id']}.json")
    with open(report_path, "w") as f:
        json.dump(performance_report, f, indent=2, default=str)

    return performance_report


def get_performance_reports() -> List[Dict[str, Any]]:
    """List all performance reports."""
    if not os.path.exists(PERFORMANCE_DIR):
        return []
    reports = []
    for fname in sorted(os.listdir(PERFORMANCE_DIR), reverse=True):
        if fname.endswith(".json"):
            with open(os.path.join(PERFORMANCE_DIR, fname)) as f:
                reports.append(json.load(f))
    reports.sort(key=lambda r: r.get("computed_at", ""), reverse=True)
    return reports


def _find_prediction_for_case(case_id: str) -> dict | None:
    """Find a prediction record for a given case_id across runs."""
    if not os.path.exists(RUNS_DIR):
        return None
    for run_id in os.listdir(RUNS_DIR):
        pred_path = os.path.join(RUNS_DIR, run_id, "predictions.json")
        if os.path.exists(pred_path):
            with open(pred_path) as f:
                pred = json.load(f)
            if pred.get("case_id") == case_id:
                return pred
    return None
