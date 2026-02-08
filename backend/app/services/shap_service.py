import numpy as np
from typing import Any, Dict, List


def compute_shap_summary(
    model, X: np.ndarray, feature_names: List[str], top_n: int = 10
) -> Dict[str, Any]:
    """Compute SHAP summary for a model. Falls back to feature importances if SHAP fails."""
    try:
        import shap

        if hasattr(model, "predict_proba"):
            explainer = shap.TreeExplainer(model)
        else:
            explainer = shap.TreeExplainer(model)

        shap_values = explainer.shap_values(X)

        # For binary classifiers, shap_values may be a list
        if isinstance(shap_values, list):
            shap_values = shap_values[1]  # Positive class

        mean_abs_shap = np.abs(shap_values).mean(axis=0)
        top_indices = np.argsort(mean_abs_shap)[::-1][:top_n]

        features = []
        for idx in top_indices:
            features.append({
                "feature": feature_names[idx],
                "mean_abs_shap": float(mean_abs_shap[idx]),
                "std_shap": float(np.std(shap_values[:, idx])),
                "min_shap": float(np.min(shap_values[:, idx])),
                "max_shap": float(np.max(shap_values[:, idx])),
            })

        return {
            "method": "TreeExplainer",
            "n_samples": int(X.shape[0]),
            "top_features": features,
        }
    except Exception:
        # Fallback to feature importances
        if hasattr(model, "feature_importances_"):
            importances = model.feature_importances_
            top_indices = np.argsort(importances)[::-1][:top_n]
            features = []
            for idx in top_indices:
                features.append({
                    "feature": feature_names[idx],
                    "mean_abs_shap": float(importances[idx]),
                    "std_shap": 0.0,
                    "min_shap": 0.0,
                    "max_shap": float(importances[idx]),
                })
            return {
                "method": "feature_importances_fallback",
                "n_samples": int(X.shape[0]),
                "top_features": features,
            }
        return {"method": "unavailable", "n_samples": 0, "top_features": []}
