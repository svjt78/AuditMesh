import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np

from app.config import settings
from app.storage import csv_storage
from app.services.drift_detector import compute_drift_report, get_drift_reports, save_drift_report
from app.services.alert_service import evaluate_alert_rules, get_alerts, check_retraining_trigger
from app.services.model_registry import get_active_model
from app.services.prometheus_metrics import (
    drift_psi,
    active_alerts,
    drift_composite_score,
    prediction_drift_psi,
    categorical_drift_psi,
    retraining_recommendations_pending,
)
from app.services.training_service import CATEGORICAL_COLS
from app.services.baseline_service import get_active_baseline, get_contracts
from app.services.performance_tracker import get_performance_reports
from app.services.audit_service import log_event

RUNS_DIR = os.path.join(settings.DATA_DIR, "runs")
DATASETS_DIR = os.path.join(settings.DATA_DIR, "datasets")

NUMERIC_FEATURES = [
    "claim_amount", "policy_tenure_days", "prior_claims_count",
    "claimant_age", "time_to_report_days", "injury_count",
    "witness_count", "annual_income",
]


def run_monitoring_checks() -> Dict[str, Any]:
    return run_monitoring_checks_windowed(window_type=None, window_size=None)


def run_monitoring_checks_windowed(
    window_type: Optional[str],
    window_size: Optional[int],
) -> Dict[str, Any]:
    """Run all monitoring checks against recent runs."""
    results = {"drift": None, "alerts": [], "runs_analyzed": 0, "data_quality": {}}

    # Get active model
    active = get_active_model()
    if not active:
        return results

    model_version_id = active["model_version_id"]
    dataset_version_id = active.get("dataset_version_id")

    numeric_features, categorical_features = _get_feature_lists(model_version_id)

    # Load reference data from baseline or training dataset
    ref_data = _load_reference_data(model_version_id, dataset_version_id, numeric_features, categorical_features)

    # Load current data from recent runs
    current_data = _load_current_data_windowed(window_type, window_size, numeric_features, categorical_features)
    results["runs_analyzed"] = current_data.get("n_runs", 0)
    results["data_quality"] = current_data.get("data_quality", {})

    # Drift detection
    if ref_data and current_data.get("features"):
        drift_report = compute_drift_report(
            reference_data=ref_data["numeric"],
            current_data=current_data["features"],
            model_version_id=model_version_id,
            numeric_features=numeric_features,
            categorical_reference=ref_data.get("categorical"),
            categorical_current=current_data.get("categorical"),
            prediction_reference=ref_data.get("prediction"),
            prediction_current=current_data.get("prediction"),
            confidence_reference=ref_data.get("confidence"),
            confidence_current=current_data.get("confidence"),
            window_config={"window_type": window_type, "window_size": window_size} if window_type and window_size else None,
            diagnostics=None,
        )

        diagnostics = compute_drift_diagnostics(
            drift_report=drift_report,
            data_quality=results.get("data_quality", {}),
            performance_reports=get_performance_reports(),
            reference_data=ref_data,
            current_data=current_data,
        )
        drift_report["diagnostics"] = diagnostics
        save_drift_report(drift_report)
        results["drift"] = drift_report

        # Update metrics
        drift_psi.labels(model_version=model_version_id).set(drift_report["overall_psi"])
        if drift_report.get("composite_drift_score") is not None:
            drift_composite_score.labels(model_version=model_version_id).set(drift_report["composite_drift_score"])
        if drift_report.get("prediction_drift"):
            prediction_drift_psi.labels(model_version=model_version_id).set(drift_report["prediction_drift"]["psi"])
        if drift_report.get("categorical_scores"):
            cat_psis = [c.get("psi", 0.0) for c in drift_report.get("categorical_scores", [])]
            categorical_drift_psi.labels(model_version=model_version_id).set(float(np.mean(cat_psis)) if cat_psis else 0.0)

        # Evaluate alert rules against drift metrics
        prediction_drift = drift_report.get("prediction_drift") or {}
        confidence_drift = drift_report.get("confidence_drift") or {}
        drift_metrics = {
            "psi": drift_report["overall_psi"],
            "prediction_drift_psi": prediction_drift.get("psi", 0.0),
            "confidence_drift_psi": confidence_drift.get("psi", 0.0),
            "composite_drift_score": drift_report.get("composite_drift_score", 0.0),
        }
        alerts = evaluate_alert_rules(drift_metrics)
        results["alerts"].extend(alerts)

        # Audit events
        log_event(
            actor="system",
            action="drift.computed",
            resource_type="model",
            resource_id=model_version_id,
            details={
                "report_id": drift_report["report_id"],
                "severity": drift_report["severity"],
                "overall_psi": drift_report["overall_psi"],
            },
        )
        _log_severity_change(model_version_id, drift_report)

        # Retraining trigger
        recommendation = check_retraining_trigger(model_version_id, drift_report.get("severity", "none"))
        if recommendation:
            log_event(
                actor="system",
                action="drift.retraining_recommended",
                resource_type="model",
                resource_id=model_version_id,
                details={"recommendation_id": recommendation.get("recommendation_id")},
            )
            retraining_recommendations_pending.labels(model_version=model_version_id).set(1)
        else:
            retraining_recommendations_pending.labels(model_version=model_version_id).set(0)

    # Data quality alerts
    dq = results.get("data_quality", {})
    if dq:
        dq_metrics = {
            "missing_rate": dq.get("missing_rate", 0.0),
            "invalid_rate": dq.get("invalid_rate", 0.0),
            "out_of_range_rate": dq.get("out_of_range_rate", 0.0),
        }
        alerts = evaluate_alert_rules(dq_metrics)
        results["alerts"].extend(alerts)

    # Update active alert gauges
    all_alerts = get_alerts()
    severities = {"info": 0, "warning": 0, "critical": 0}
    for a in all_alerts:
        sev = a.get("severity", "info")
        if sev in severities and a.get("status") == "open":
            severities[sev] += 1
    for sev, count in severities.items():
        active_alerts.labels(severity=sev).set(count)

    return results


def _get_feature_lists(model_version_id: str) -> tuple[list, list]:
    contracts = get_contracts()
    contract = next((c for c in contracts if c.get("model_version_id") == model_version_id), None)

    if contract:
        numeric_features = [f["name"] for f in contract.get("features", []) if f.get("role") == "numeric"]
        categorical_features = [f["name"] for f in contract.get("features", []) if f.get("role") == "categorical"]
    else:
        numeric_features = NUMERIC_FEATURES
        categorical_features = CATEGORICAL_COLS

    return numeric_features, categorical_features


def _load_reference_data(
    model_version_id: str,
    dataset_version_id: Optional[str],
    numeric_features: List[str],
    categorical_features: List[str],
) -> Dict[str, Any] | None:
    baseline = get_active_baseline(model_version_id)
    if baseline:
        numeric = {k: np.array(v) for k, v in baseline.get("numeric_reference", {}).items()}
        prediction = baseline.get("prediction_reference")
        confidence = baseline.get("confidence_reference")
        return {
            "numeric": numeric,
            "categorical": baseline.get("categorical_reference", {}),
            "prediction": np.array(prediction) if prediction else None,
            "confidence": np.array(confidence) if confidence else None,
        }

    if not dataset_version_id:
        return None

    dataset_dir = os.path.join(DATASETS_DIR, dataset_version_id)
    train_path = os.path.join(dataset_dir, "train.csv")
    if not os.path.exists(train_path):
        return None

    df = csv_storage.read_csv(train_path)
    numeric = {}
    for feat in numeric_features:
        if feat in df.columns:
            numeric[feat] = df[feat].values.astype(float)

    categorical = {}
    for feat in categorical_features:
        if feat in df.columns:
            counts = df[feat].astype(str).value_counts().to_dict()
            categorical[feat] = {str(k): int(v) for k, v in counts.items()}

    return {"numeric": numeric, "categorical": categorical, "prediction": None, "confidence": None}


def _load_current_data_windowed(
    window_type: Optional[str],
    window_size: Optional[int],
    numeric_features: List[str],
    categorical_features: List[str],
) -> Dict[str, Any]:
    if not os.path.exists(RUNS_DIR):
        return {"features": {}, "categorical": {}, "n_runs": 0, "data_quality": {}, "prediction": None, "confidence": None}

    snapshots = []
    for run_id in os.listdir(RUNS_DIR):
        run_dir = os.path.join(RUNS_DIR, run_id)
        snapshot_path = os.path.join(run_dir, "monitoring_snapshot.json")
        if os.path.exists(snapshot_path):
            try:
                with open(snapshot_path) as f:
                    snapshots.append(json.load(f))
            except Exception:
                continue

    snapshots.sort(key=lambda s: s.get("timestamp", ""))

    if window_type == "count" and window_size:
        snapshots = snapshots[-int(window_size):]
    elif window_type == "time" and window_size:
        cutoff = datetime.now(timezone.utc).timestamp() - (int(window_size) * 60)
        filtered = []
        for s in snapshots:
            ts = s.get("timestamp")
            if not ts:
                continue
            try:
                ts_epoch = datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
            except Exception:
                continue
            if ts_epoch >= cutoff:
                filtered.append(s)
        snapshots = filtered

    all_features = {feat: [] for feat in numeric_features}
    categorical_counts = {feat: {} for feat in categorical_features}
    dq_missing = []
    dq_invalid = []
    dq_oor = []
    predictions = []
    confidences = []
    latencies = []

    for snapshot in snapshots:
        feat_summary = snapshot.get("feature_summary", {})
        raw_cats = snapshot.get("raw_categorical_features", {})
        dq = snapshot.get("data_quality", {})
        pred = snapshot.get("prediction", {})
        latency = snapshot.get("latency_ms")
        if latency is not None:
            try:
                latencies.append(float(latency))
            except (TypeError, ValueError):
                pass

        if dq:
            dq_missing.append(float(dq.get("missing_rate", 0.0)))
            dq_invalid.append(float(dq.get("invalid_rate", 0.0)))
            dq_oor.append(float(dq.get("out_of_range_rate", 0.0)))

        for feat in numeric_features:
            if feat in feat_summary:
                try:
                    all_features[feat].append(float(feat_summary[feat]))
                except (ValueError, TypeError):
                    pass

        for feat in categorical_features:
            val = raw_cats.get(feat)
            if val is None:
                continue
            key = str(val)
            counts = categorical_counts.get(feat, {})
            counts[key] = counts.get(key, 0) + 1
            categorical_counts[feat] = counts

        if pred.get("probability") is not None:
            predictions.append(float(pred.get("probability")))
        elif pred.get("value") is not None:
            predictions.append(float(pred.get("value")))
        if pred.get("confidence") is not None:
            confidences.append(float(pred.get("confidence")))

    features = {feat: np.array(values) for feat, values in all_features.items() if values}

    data_quality = {}
    if snapshots:
        data_quality = {
            "missing_rate": float(np.mean(dq_missing)) if dq_missing else 0.0,
            "invalid_rate": float(np.mean(dq_invalid)) if dq_invalid else 0.0,
            "out_of_range_rate": float(np.mean(dq_oor)) if dq_oor else 0.0,
        }

    return {
        "features": features,
        "categorical": categorical_counts,
        "n_runs": len(snapshots),
        "data_quality": data_quality,
        "prediction": np.array(predictions) if predictions else None,
        "confidence": np.array(confidences) if confidences else None,
        "latencies": np.array(latencies) if latencies else None,
    }


def compute_drift_diagnostics(
    drift_report: Optional[Dict[str, Any]],
    data_quality: Dict[str, Any],
    performance_reports: List[Dict[str, Any]],
    reference_data: Optional[Dict[str, Any]] = None,
    current_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    if not drift_report:
        return {
            "top_drifting_features": [],
            "dq_flags": [],
            "performance_delta": None,
            "root_cause_hints": ["insufficient data"],
        }

    numeric_scores = drift_report.get("feature_scores", [])
    categorical_scores = drift_report.get("categorical_scores", [])

    combined = []
    for s in numeric_scores:
        combined.append({"feature": s.get("feature"), "psi": s.get("psi", 0.0), "type": "numeric"})
    for s in categorical_scores:
        combined.append({"feature": s.get("feature"), "psi": s.get("psi", 0.0), "type": "categorical"})

    combined.sort(key=lambda x: x.get("psi", 0.0), reverse=True)
    top_drifting = combined[:5]

    dq_flags = []
    if data_quality.get("missing_rate", 0.0) >= 0.05:
        dq_flags.append("high_missing_rate")
    if data_quality.get("invalid_rate", 0.0) >= 0.02:
        dq_flags.append("high_invalid_rate")
    if data_quality.get("out_of_range_rate", 0.0) >= 0.02:
        dq_flags.append("high_out_of_range_rate")

    perf_delta = None
    if performance_reports and len(performance_reports) >= 2:
        latest = performance_reports[0]
        prev = performance_reports[1]
        latest_auc = latest.get("metrics", {}).get("auc_roc")
        prev_auc = prev.get("metrics", {}).get("auc_roc")
        if latest_auc is not None and prev_auc is not None:
            perf_delta = float(latest_auc) - float(prev_auc)

    hints = []
    if drift_report.get("severity") in ("moderate", "severe") and dq_flags:
        hints.append("data pipeline issue")
    if drift_report.get("severity") in ("moderate", "severe") and perf_delta is not None and perf_delta < -0.02:
        hints.append("population shift")
    if not hints:
        hints.append("uncertain")

    histograms = _build_histograms(top_drifting, reference_data, current_data)

    return {
        "top_drifting_features": top_drifting,
        "dq_flags": dq_flags,
        "performance_delta": perf_delta,
        "root_cause_hints": hints,
        "histograms": histograms,
    }


def _log_severity_change(model_version_id: str, drift_report: Dict[str, Any]) -> None:
    reports = get_drift_reports()
    previous = None
    for report in reports:
        if report.get("model_version_id") == model_version_id and report.get("report_id") != drift_report.get("report_id"):
            previous = report
            break

    if previous and previous.get("severity") != drift_report.get("severity"):
        log_event(
            actor="system",
            action="drift.severity_changed",
            resource_type="model",
            resource_id=model_version_id,
            details={
                "previous": previous.get("severity"),
                "current": drift_report.get("severity"),
                "report_id": drift_report.get("report_id"),
            },
        )


def _build_histograms(
    top_drifting: List[Dict[str, Any]],
    reference_data: Optional[Dict[str, Any]],
    current_data: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    hist = {
        "numeric": {},
        "categorical": {},
        "prediction": None,
        "confidence": None,
        "latency": None,
    }

    if not reference_data or not current_data:
        return hist

    ref_numeric = reference_data.get("numeric", {})
    cur_numeric = current_data.get("features", {})
    ref_categorical = reference_data.get("categorical", {})
    cur_categorical = current_data.get("categorical", {})

    for f in top_drifting:
        if f.get("type") == "numeric":
            name = f.get("feature")
            ref = ref_numeric.get(name)
            cur = cur_numeric.get(name)
            if ref is None or cur is None or len(ref) == 0 or len(cur) == 0:
                continue
            bins = _percentile_bins(ref, 10)
            if bins is None:
                continue
            ref_counts = np.histogram(ref, bins=bins)[0].tolist()
            cur_counts = np.histogram(cur, bins=bins)[0].tolist()
            hist["numeric"][name] = {
                "bins": [float(b) for b in bins],
                "ref_counts": ref_counts,
                "cur_counts": cur_counts,
            }
        elif f.get("type") == "categorical":
            name = f.get("feature")
            ref = ref_categorical.get(name, {})
            cur = cur_categorical.get(name, {})
            if not ref and not cur:
                continue
            categories = sorted(set(ref.keys()) | set(cur.keys()))
            hist["categorical"][name] = {
                "categories": categories,
                "ref_counts": [int(ref.get(c, 0)) for c in categories],
                "cur_counts": [int(cur.get(c, 0)) for c in categories],
            }

    pred_ref = reference_data.get("prediction")
    pred_cur = current_data.get("prediction")
    if pred_ref is not None and pred_cur is not None and pred_ref.size and pred_cur.size:
        pred_hist = _value_histogram(pred_ref, pred_cur, bins=10)
        hist["prediction"] = pred_hist

    conf_ref = reference_data.get("confidence")
    conf_cur = current_data.get("confidence")
    if conf_ref is not None and conf_cur is not None and conf_ref.size and conf_cur.size:
        conf_hist = _value_histogram(conf_ref, conf_cur, bins=10)
        hist["confidence"] = conf_hist

    lat = current_data.get("latencies")
    if lat is not None and lat.size:
        lat_hist = _single_histogram(lat, bins=10)
        hist["latency"] = lat_hist

    return hist


def _percentile_bins(values: np.ndarray, n_bins: int) -> Optional[np.ndarray]:
    try:
        breakpoints = np.percentile(values, np.linspace(0, 100, n_bins + 1))
        breakpoints = np.unique(breakpoints)
        if len(breakpoints) < 2:
            return None
        return breakpoints
    except Exception:
        return None


def _value_histogram(ref: np.ndarray, cur: np.ndarray, bins: int = 10) -> Dict[str, Any]:
    min_v = float(min(ref.min(), cur.min()))
    max_v = float(max(ref.max(), cur.max()))
    if min_v == max_v:
        max_v = min_v + 1.0
    bin_edges = np.linspace(min_v, max_v, bins + 1)
    ref_counts = np.histogram(ref, bins=bin_edges)[0].tolist()
    cur_counts = np.histogram(cur, bins=bin_edges)[0].tolist()
    return {
        "bins": [float(b) for b in bin_edges],
        "ref_counts": ref_counts,
        "cur_counts": cur_counts,
    }


def _single_histogram(values: np.ndarray, bins: int = 10) -> Dict[str, Any]:
    min_v = float(values.min())
    max_v = float(values.max())
    if min_v == max_v:
        max_v = min_v + 1.0
    bin_edges = np.linspace(min_v, max_v, bins + 1)
    counts = np.histogram(values, bins=bin_edges)[0].tolist()
    return {
        "bins": [float(b) for b in bin_edges],
        "counts": counts,
    }
