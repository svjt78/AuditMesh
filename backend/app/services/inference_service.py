import json
import os
import time
import uuid
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd

from app.config import settings
from app.storage import csv_storage, hashing
from app.services.deployment_service import get_active_deployment, choose_model_for_request
from app.services.feature_service import compute_features
from app.services.shap_service import compute_shap_summary
from app.services.trace_service import create_trace, append_trace_event
from app.services.audit_service import log_event
from app.services.gate_engine import run_runtime_gates
from app.services.drift_detector import get_drift_reports
from app.services.sli_service import compute_slis
from app.services.model_registry import get_model
from app.services.dataset_service import get_dataset_schema
from app.services.prometheus_metrics import predictions_total, prediction_latency
from app.services.training_service import CATEGORICAL_COLS

RUNS_DIR = os.path.join(settings.DATA_DIR, "runs")


def score_case(
    case_id: str,
    raw_features: dict,
    model_version_id_override: str | None = None,
    bypass_runtime_gates: bool = False,
    force_artifact_path: str | None = None,
) -> dict:
    """Score a case using the active model deployment or a pinned model."""
    run_id = f"run-{uuid.uuid4().hex[:12]}"
    run_dir = os.path.join(RUNS_DIR, run_id)
    os.makedirs(run_dir, exist_ok=True)

    # Initialize trace
    trace_path = create_trace(run_dir)
    start_time = time.time()

    # Step 1: Save inputs
    inputs_path = os.path.join(run_dir, "inputs.json")
    with open(inputs_path, "w") as f:
        json.dump({"case_id": case_id, "features": raw_features}, f, indent=2, default=str)
    append_trace_event(trace_path, "input_received", {
        "case_id": case_id,
        "feature_count": len(raw_features),
    })

    # Step 2: Resolve model
    if model_version_id_override:
        model_entry = get_model(model_version_id_override)
        if not model_entry:
            raise ValueError("Pinned model not found")
        model_version_id = model_entry["model_version_id"]
        artifact_path = force_artifact_path or model_entry.get("artifact_path", "")
    else:
        deployment = get_active_deployment()
        if not deployment:
            raise ValueError("No active model deployment found")
        chosen = choose_model_for_request(deployment)
        model_version_id = chosen["model_version_id"]
        artifact_path = chosen["artifact_path"]
        deployment_variant = "challenger" if chosen.get("is_challenger") else "champion"
    model_path = os.path.join(artifact_path, "model.joblib")

    # Runtime policy gates
    drift_reports = get_drift_reports()
    latest_drift = drift_reports[0] if drift_reports else {}
    slis = compute_slis().get("slis", {})
    runtime_context = {
        "drift": {
            "overall_psi": latest_drift.get("overall_psi", 0.0),
            "severity": latest_drift.get("severity", "none"),
        },
        "slis": slis,
    }
    if not bypass_runtime_gates:
        runtime_gates = run_runtime_gates(runtime_context)
        if not all(g.get("passed") for g in runtime_gates):
            log_event(
                actor="system",
                action="runtime.gate_blocked",
                resource_type="model",
                resource_id=model_version_id,
                details={"gates": runtime_gates},
            )
            raise ValueError("Runtime policy gates blocked scoring")

    bundle = joblib.load(model_path)
    model = bundle["model"]
    label_encoders = bundle["label_encoders"]

    # Load signature for feature names
    sig_path = os.path.join(artifact_path, "signature.json")
    with open(sig_path) as f:
        signature = json.load(f)
    feature_names = signature["input_features"]

    append_trace_event(trace_path, "model_loaded", {
        "model_version_id": model_version_id,
        "model_class": signature["model_class"],
    })

    # Step 3: Compute features
    feature_start = time.time()
    features_df = compute_features(raw_features, label_encoders, feature_names)
    feature_duration = (time.time() - feature_start) * 1000

    # Save features
    features_path = os.path.join(run_dir, "features.csv")
    csv_storage.write_csv(features_path, features_df)
    append_trace_event(trace_path, "feature_compute", {
        "duration_ms": round(feature_duration, 2),
    })

    # Step 4: Predict
    predict_start = time.time()
    X = features_df.values

    prediction = {}
    if hasattr(model, "predict_proba"):
        probas = model.predict_proba(X)[0]
        pred_class = int(model.predict(X)[0])
        prediction = {
            "class": pred_class,
            "probability": float(probas[1]),
            "confidence": float(max(probas)),
        }
    else:
        pred_value = float(model.predict(X)[0])
        prediction = {
            "value": pred_value,
        }
    predict_duration = (time.time() - predict_start) * 1000
    predictions_total.labels(model_version=model_version_id).inc()
    prediction_latency.observe(predict_duration / 1000.0)

    # Save predictions
    pred_payload = {
        "run_id": run_id,
        "case_id": case_id,
        "model_version_id": model_version_id,
        "deployment_variant": deployment_variant if model_version_id_override is None else "pinned",
        "prediction": prediction,
        "predicted_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(os.path.join(run_dir, "predictions.json"), "w") as f:
        json.dump(pred_payload, f, indent=2, default=str)

    append_trace_event(trace_path, "prediction", {
        "duration_ms": round(predict_duration, 2),
        "prediction": prediction,
    })

    # Step 5: SHAP explanation
    shap_start = time.time()
    shap_summary = compute_shap_summary(model, X, feature_names, top_n=10)
    shap_duration = (time.time() - shap_start) * 1000

    with open(os.path.join(run_dir, "shap_summary.json"), "w") as f:
        json.dump(shap_summary, f, indent=2, default=str)

    append_trace_event(trace_path, "shap_compute", {
        "duration_ms": round(shap_duration, 2),
        "top_feature": shap_summary["top_features"][0]["feature"] if shap_summary["top_features"] else None,
    })

    # Step 6: Monitoring snapshot
    total_duration = (time.time() - start_time) * 1000
    data_quality = _compute_data_quality(raw_features, model_version_id)
    monitoring_snapshot = {
        "run_id": run_id,
        "model_version_id": model_version_id,
        "latency_ms": round(total_duration, 2),
        "deployment_variant": deployment_variant if model_version_id_override is None else "pinned",
        "feature_summary": {
            col: float(features_df[col].iloc[0]) if features_df[col].dtype != "object" else str(features_df[col].iloc[0])
            for col in features_df.columns
        },
        "raw_categorical_features": {
            col: raw_features.get(col)
            for col in CATEGORICAL_COLS
            if col in raw_features
        },
        "prediction": prediction,
        "data_quality": data_quality,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with open(os.path.join(run_dir, "monitoring_snapshot.json"), "w") as f:
        json.dump(monitoring_snapshot, f, indent=2, default=str)

    append_trace_event(trace_path, "completed", {
        "total_duration_ms": round(total_duration, 2),
    })

    # Audit log
    log_event(
        actor="system",
        action="case.scored",
        resource_type="run",
        resource_id=run_id,
        details={
            "case_id": case_id,
            "model_version_id": model_version_id,
            "latency_ms": round(total_duration, 2),
        },
    )

    return {
        "run_id": run_id,
        "case_id": case_id,
        "model_version_id": model_version_id,
        "prediction": prediction,
        "shap_top_features": shap_summary.get("top_features", []),
        "trace_path": run_dir,
    }


def _compute_data_quality(raw_features: dict, model_version_id: str) -> dict:
    """Compute basic data quality metrics using dataset schema if available."""
    missing = 0
    invalid = 0
    out_of_range = 0
    total = 0

    model = get_model(model_version_id)
    dataset_schema = None
    if model:
        dataset_schema = get_dataset_schema(model.get("dataset_version_id", ""))

    feature_columns = []
    schema_by_name = {}
    if dataset_schema:
        feature_columns = dataset_schema.get("feature_columns", [])
        for col in dataset_schema.get("columns", []):
            schema_by_name[col.get("name")] = col
    else:
        feature_columns = list(raw_features.keys())

    for feat in feature_columns:
        total += 1
        val = raw_features.get(feat)
        if val is None:
            missing += 1
            continue

        col_schema = schema_by_name.get(feat, {})
        col_type = col_schema.get("type")
        if col_type in ("integer", "float"):
            try:
                fval = float(val)
            except (TypeError, ValueError):
                invalid += 1
                continue
            min_v = col_schema.get("min")
            max_v = col_schema.get("max")
            if min_v is not None and fval < float(min_v):
                out_of_range += 1
            if max_v is not None and fval > float(max_v):
                out_of_range += 1
        elif col_type == "categorical":
            categories = col_schema.get("categories", [])
            if categories and str(val) not in set(str(c) for c in categories):
                invalid += 1

    total = max(total, 1)
    return {
        "missing_count": missing,
        "missing_rate": missing / total,
        "invalid_count": invalid,
        "invalid_rate": invalid / total,
        "out_of_range_count": out_of_range,
        "out_of_range_rate": out_of_range / total,
        "total_features": total,
    }
