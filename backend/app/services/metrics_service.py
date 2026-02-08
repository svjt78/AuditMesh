import numpy as np
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    mean_squared_error,
    mean_absolute_error,
    brier_score_loss,
)
from sklearn.calibration import calibration_curve
from typing import Any, Dict, List


def compute_classification_metrics(
    y_true: np.ndarray, y_pred: np.ndarray, y_pred_proba: np.ndarray
) -> Dict[str, Any]:
    """Compute standard classification metrics."""
    return {
        "auc_roc": float(roc_auc_score(y_true, y_pred_proba)),
        "auc_pr": float(average_precision_score(y_true, y_pred_proba)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "rmse": None,
    }


def compute_regression_metrics(
    y_true: np.ndarray, y_pred: np.ndarray
) -> Dict[str, Any]:
    """Compute standard regression metrics."""
    return {
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "r2": float(1 - np.sum((y_true - y_pred) ** 2) / np.sum((y_true - np.mean(y_true)) ** 2)),
        "auc_roc": None,
    }


def compute_calibration(
    y_true: np.ndarray, y_pred_proba: np.ndarray, n_bins: int = 10
) -> Dict[str, Any]:
    """Compute calibration metrics."""
    brier = float(brier_score_loss(y_true, y_pred_proba))

    prob_true, prob_pred = calibration_curve(y_true, y_pred_proba, n_bins=n_bins)

    # Expected Calibration Error
    bin_sizes = np.histogram(y_pred_proba, bins=n_bins, range=(0, 1))[0]
    nonzero = bin_sizes > 0
    ece = float(
        np.sum(np.abs(prob_true - prob_pred) * bin_sizes[nonzero[:len(prob_true)]]) / np.sum(bin_sizes[nonzero[:len(prob_true)]])
    ) if len(prob_true) > 0 else 0.0

    bins = []
    for i in range(len(prob_true)):
        bins.append({
            "bin": i,
            "mean_predicted_probability": float(prob_pred[i]),
            "fraction_of_positives": float(prob_true[i]),
        })

    return {
        "brier_score": brier,
        "expected_calibration_error": ece,
        "n_bins": n_bins,
        "calibration_bins": bins,
    }


def compute_fairness(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    protected_attribute: np.ndarray,
) -> Dict[str, Any]:
    """Compute fairness metrics across groups of a protected attribute."""
    groups = np.unique(protected_attribute)
    group_metrics: List[Dict[str, Any]] = []

    for group in groups:
        mask = protected_attribute == group
        if mask.sum() < 5:
            continue
        group_y_true = y_true[mask]
        group_y_pred = y_pred[mask]
        positive_rate = float(group_y_pred.mean())
        accuracy = float(accuracy_score(group_y_true, group_y_pred))
        group_metrics.append({
            "group": str(group),
            "count": int(mask.sum()),
            "positive_prediction_rate": positive_rate,
            "accuracy": accuracy,
        })

    # Demographic parity: max difference in positive prediction rates
    rates = [g["positive_prediction_rate"] for g in group_metrics]
    dp_delta = float(max(rates) - min(rates)) if rates else 0.0

    return {
        "protected_attribute": "state",
        "demographic_parity_delta": dp_delta,
        "group_metrics": group_metrics,
    }
