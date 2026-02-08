import json
import os
import uuid
from datetime import datetime, timezone

import numpy as np
from scipy import stats
from typing import Any, Dict, List, Optional

from app.config import settings

DRIFT_DIR = os.path.join(settings.DATA_DIR, "monitoring", "drift")


def compute_psi(
    reference: np.ndarray, current: np.ndarray, n_bins: int = 10
) -> float:
    """Compute Population Stability Index between two distributions."""
    # Create bins from reference
    breakpoints = np.percentile(reference, np.linspace(0, 100, n_bins + 1))
    breakpoints = np.unique(breakpoints)

    ref_counts = np.histogram(reference, bins=breakpoints)[0]
    cur_counts = np.histogram(current, bins=breakpoints)[0]

    # Add small epsilon to avoid division by zero
    eps = 1e-6
    ref_pct = ref_counts / (ref_counts.sum() + eps) + eps
    cur_pct = cur_counts / (cur_counts.sum() + eps) + eps

    psi = float(np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct)))
    return max(psi, 0.0)


def compute_ks_test(
    reference: np.ndarray, current: np.ndarray
) -> Dict[str, float]:
    """Compute two-sample Kolmogorov-Smirnov test."""
    statistic, p_value = stats.ks_2samp(reference, current)
    return {
        "statistic": float(statistic),
        "p_value": float(p_value),
        "significant": bool(p_value < 0.05),
    }


def classify_drift_severity(psi: float) -> str:
    """Classify drift severity based on PSI value."""
    if psi < 0.1:
        return "none"
    elif psi < 0.25:
        return "moderate"
    else:
        return "severe"


def compute_drift_report(
    reference_data: Dict[str, np.ndarray],
    current_data: Dict[str, np.ndarray],
    model_version_id: str,
    numeric_features: List[str],
    categorical_reference: Optional[Dict[str, Dict[str, int]]] = None,
    categorical_current: Optional[Dict[str, Dict[str, int]]] = None,
    prediction_reference: Optional[np.ndarray] = None,
    prediction_current: Optional[np.ndarray] = None,
    confidence_reference: Optional[np.ndarray] = None,
    confidence_current: Optional[np.ndarray] = None,
    window_config: Optional[Dict[str, Any]] = None,
    diagnostics: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compute a full drift report for all features."""
    feature_scores = []
    psi_values = []

    for feature in numeric_features:
        if feature not in reference_data or feature not in current_data:
            continue

        ref = reference_data[feature]
        cur = current_data[feature]

        if ref.size == 0 or cur.size == 0:
            continue
        psi = compute_psi(ref, cur)
        ks = compute_ks_test(ref, cur)
        psi_values.append(psi)

        feature_scores.append({
            "feature": feature,
            "psi": psi,
            "severity": classify_drift_severity(psi),
            "ks_statistic": ks["statistic"],
            "ks_p_value": ks["p_value"],
            "ks_significant": ks["significant"],
        })

    categorical_scores = []
    categorical_psis = []
    if categorical_reference and categorical_current:
        for feature, ref_freq in categorical_reference.items():
            cur_freq = categorical_current.get(feature)
            if not cur_freq:
                continue
            cat = compute_categorical_drift(ref_freq, cur_freq)
            categorical_scores.append({
                "feature": feature,
                "psi": cat["psi"],
                "severity": classify_drift_severity(cat["psi"]),
                "chi_square_statistic": cat["chi_square_statistic"],
                "chi_square_p_value": cat["chi_square_p_value"],
                "chi_square_significant": cat["chi_square_significant"],
                "new_categories": cat["new_categories"],
                "missing_categories": cat["missing_categories"],
            })
            categorical_psis.append(cat["psi"])

    prediction_drift = None
    if prediction_reference is not None and prediction_current is not None:
        if prediction_reference.size > 0 and prediction_current.size > 0:
            pred = compute_prediction_drift(prediction_reference, prediction_current)
            prediction_drift = pred

    confidence_drift = None
    if confidence_reference is not None and confidence_current is not None:
        if confidence_reference.size > 0 and confidence_current.size > 0:
            conf = compute_confidence_drift(confidence_reference, confidence_current)
            confidence_drift = conf

    composite_score = compute_composite_drift_score(
        numeric_psis=psi_values,
        categorical_psis=categorical_psis,
        prediction_psi=prediction_drift["psi"] if prediction_drift else None,
    )

    overall_psi = float(np.mean(psi_values)) if psi_values else 0.0
    severity_score = composite_score if composite_score is not None else overall_psi
    severity = classify_drift_severity(severity_score)

    drifted_numeric = len([f for f in feature_scores if f["severity"] != "none"])
    drifted_categorical = len([f for f in categorical_scores if f["severity"] != "none"])

    report = {
        "report_id": f"drift-{uuid.uuid4().hex[:12]}",
        "model_version_id": model_version_id,
        "computed_at": datetime.now(timezone.utc).isoformat(),
        "overall_psi": overall_psi,
        "severity": severity,
        "feature_count": len(feature_scores) + len(categorical_scores),
        "drifted_features": drifted_numeric + drifted_categorical,
        "feature_scores": feature_scores,
        "categorical_scores": categorical_scores,
        "prediction_drift": prediction_drift,
        "confidence_drift": confidence_drift,
        "composite_drift_score": composite_score,
        "window_config": window_config,
        "diagnostics": diagnostics,
    }

    save_drift_report(report)

    return report


def get_drift_reports() -> List[Dict[str, Any]]:
    """List all drift reports."""
    if not os.path.exists(DRIFT_DIR):
        return []
    reports = []
    for fname in sorted(os.listdir(DRIFT_DIR), reverse=True):
        if fname.endswith(".json"):
            with open(os.path.join(DRIFT_DIR, fname)) as f:
                reports.append(json.load(f))
    reports.sort(key=lambda r: r.get("computed_at", ""), reverse=True)
    return reports


def get_drift_report(report_id: str) -> Dict[str, Any] | None:
    """Get a single drift report by id."""
    report_path = os.path.join(DRIFT_DIR, f"{report_id}.json")
    if not os.path.exists(report_path):
        return None
    with open(report_path) as f:
        return json.load(f)


def save_drift_report(report: Dict[str, Any]) -> None:
    """Persist a drift report to disk."""
    os.makedirs(DRIFT_DIR, exist_ok=True)
    report_path = os.path.join(DRIFT_DIR, f"{report['report_id']}.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)


def compute_categorical_drift(
    reference_freq: Dict[str, int],
    current_freq: Dict[str, int],
) -> Dict[str, Any]:
    """Compute categorical drift using PSI + chi-square test."""
    categories = sorted(set(reference_freq.keys()) | set(current_freq.keys()))
    ref_counts = np.array([reference_freq.get(c, 0) for c in categories], dtype=float)
    cur_counts = np.array([current_freq.get(c, 0) for c in categories], dtype=float)

    eps = 1e-6
    ref_pct = ref_counts / (ref_counts.sum() + eps) + eps
    cur_pct = cur_counts / (cur_counts.sum() + eps) + eps
    psi = float(np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct)))

    # Chi-square test expects expected frequencies in counts
    try:
        statistic, p_value = stats.chisquare(f_obs=cur_counts, f_exp=ref_counts + eps)
    except Exception:
        statistic, p_value = 0.0, 1.0

    new_categories = [c for c in categories if c not in reference_freq]
    missing_categories = [c for c in categories if c not in current_freq]

    return {
        "psi": max(psi, 0.0),
        "chi_square_statistic": float(statistic),
        "chi_square_p_value": float(p_value),
        "chi_square_significant": bool(p_value < 0.05),
        "new_categories": new_categories,
        "missing_categories": missing_categories,
    }


def compute_prediction_drift(
    reference_preds: np.ndarray,
    current_preds: np.ndarray,
) -> Dict[str, Any]:
    """Compute drift on prediction outputs."""
    psi = compute_psi(reference_preds, current_preds)
    ks = compute_ks_test(reference_preds, current_preds)
    return {
        "psi": psi,
        "ks_statistic": ks["statistic"],
        "ks_p_value": ks["p_value"],
        "ks_significant": ks["significant"],
        "severity": classify_drift_severity(psi),
    }


def compute_confidence_drift(
    reference_conf: np.ndarray,
    current_conf: np.ndarray,
) -> Dict[str, Any]:
    """Compute drift on confidence scores."""
    psi = compute_psi(reference_conf, current_conf)
    ks = compute_ks_test(reference_conf, current_conf)
    return {
        "psi": psi,
        "ks_statistic": ks["statistic"],
        "ks_p_value": ks["p_value"],
        "ks_significant": ks["significant"],
        "severity": classify_drift_severity(psi),
    }


def compute_composite_drift_score(
    numeric_psis: List[float],
    categorical_psis: List[float],
    prediction_psi: Optional[float],
) -> float | None:
    """Weighted composite drift score across numeric, categorical, and prediction drift."""
    numeric_score = float(np.mean(numeric_psis)) if numeric_psis else None
    categorical_score = float(np.mean(categorical_psis)) if categorical_psis else None

    weights = []
    values = []
    if numeric_score is not None:
        weights.append(0.4)
        values.append(numeric_score)
    if categorical_score is not None:
        weights.append(0.3)
        values.append(categorical_score)
    if prediction_psi is not None:
        weights.append(0.3)
        values.append(float(prediction_psi))

    if not weights:
        return None
    total_weight = sum(weights)
    return float(sum(v * w for v, w in zip(values, weights)) / total_weight)
