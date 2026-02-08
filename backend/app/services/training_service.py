import json
import os
import uuid
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestRegressor
from sklearn.preprocessing import LabelEncoder

from app.config import settings
from app.storage import json_storage, csv_storage, hashing
from app.services.metrics_service import (
    compute_classification_metrics,
    compute_regression_metrics,
    compute_calibration,
    compute_fairness,
)
from app.services.shap_service import compute_shap_summary
from app.services.audit_service import log_event
from app.services.prometheus_metrics import training_jobs_total, model_auc

MODELS_REGISTRY = os.path.join(settings.DATA_DIR, "registries", "models.json")
ARTIFACTS_DIR = os.path.join(settings.DATA_DIR, "artifacts", "models")
DATASETS_DIR = os.path.join(settings.DATA_DIR, "datasets")

# Categorical columns that need encoding
CATEGORICAL_COLS = [
    "loss_type", "state", "policy_type", "employment_status", "credit_score_band"
]


def _prepare_features(df: pd.DataFrame, label_encoders: dict = None, fit: bool = False):
    """Encode categorical columns and return feature matrix + encoders."""
    df = df.copy()
    if label_encoders is None:
        label_encoders = {}

    for col in CATEGORICAL_COLS:
        if col in df.columns:
            if fit:
                le = LabelEncoder()
                df[col] = le.fit_transform(df[col].astype(str))
                label_encoders[col] = le
            elif col in label_encoders:
                le = label_encoders[col]
                # Handle unseen labels
                df[col] = df[col].astype(str).map(
                    lambda x, _le=le: (
                        _le.transform([x])[0] if x in _le.classes_ else -1
                    )
                )
    return df, label_encoders


def train_model(
    dataset_version_id: str,
    model_name: str = "fraud_classifier",
    model_type: str = "gradient_boosting",
    hyperparameters: dict = None,
) -> dict:
    """Train a model on the given dataset and register it."""
    if hyperparameters is None:
        hyperparameters = {}

    # Load dataset
    dataset_dir = os.path.join(DATASETS_DIR, dataset_version_id)
    train_path = os.path.join(dataset_dir, "train.csv")
    eval_path = os.path.join(dataset_dir, "eval.csv")

    if not os.path.exists(train_path):
        raise FileNotFoundError(f"Training data not found: {train_path}")

    train_df = csv_storage.read_csv(train_path)
    eval_df = csv_storage.read_csv(eval_path)

    # Determine target
    if model_type == "gradient_boosting":
        target_col = "is_fraud"
    else:
        target_col = "predicted_loss_amount"

    # Prepare features
    feature_cols = [c for c in train_df.columns if c != target_col]
    train_features, label_encoders = _prepare_features(
        train_df[feature_cols], fit=True
    )
    eval_features, _ = _prepare_features(
        eval_df[feature_cols], label_encoders=label_encoders
    )

    X_train = train_features.values
    y_train = train_df[target_col].values
    X_eval = eval_features.values
    y_eval = eval_df[target_col].values

    # Train model
    if model_type == "gradient_boosting":
        default_params = {
            "n_estimators": 100,
            "max_depth": 5,
            "learning_rate": 0.1,
            "random_state": settings.SEED,
        }
        default_params.update(hyperparameters)
        model = GradientBoostingClassifier(**default_params)
    else:
        default_params = {
            "n_estimators": 100,
            "max_depth": 10,
            "random_state": settings.SEED,
        }
        default_params.update(hyperparameters)
        model = RandomForestRegressor(**default_params)

    model.fit(X_train, y_train)
    training_jobs_total.inc()

    # Compute metrics
    if model_type == "gradient_boosting":
        y_pred_proba = model.predict_proba(X_eval)[:, 1]
        y_pred = model.predict(X_eval)
        metrics = compute_classification_metrics(y_eval, y_pred, y_pred_proba)
        calibration = compute_calibration(y_eval, y_pred_proba)
        fairness = compute_fairness(
            y_eval, y_pred, eval_df["state"].values
        )
        eval_predictions_payload = {
            "model_version_id": None,
            "type": "classification",
            "predictions": y_pred.tolist(),
            "probabilities": y_pred_proba.tolist(),
            "confidence": np.maximum(y_pred_proba, 1.0 - y_pred_proba).tolist(),
        }
    else:
        y_pred = model.predict(X_eval)
        metrics = compute_regression_metrics(y_eval, y_pred)
        calibration = {"not_applicable": True}
        fairness = {"not_applicable": True}
        eval_predictions_payload = {
            "model_version_id": None,
            "type": "regression",
            "predictions": y_pred.tolist(),
            "probabilities": None,
            "confidence": None,
        }

    # Compute SHAP
    shap_summary = compute_shap_summary(model, X_eval[:100], feature_cols)

    # Save artifacts
    existing = json_storage.find_all(MODELS_REGISTRY, filters={"name": model_name})
    version = len(existing) + 1
    model_version_id = f"mdl-{model_name}-v{version}-{uuid.uuid4().hex[:8]}"

    if metrics.get("auc_roc") is not None:
        model_auc.labels(model_version=model_version_id).set(metrics["auc_roc"])

    artifact_dir = os.path.join(ARTIFACTS_DIR, model_version_id)
    os.makedirs(artifact_dir, exist_ok=True)

    # Save model
    model_path = os.path.join(artifact_dir, "model.joblib")
    joblib.dump({"model": model, "label_encoders": label_encoders}, model_path)

    # Save metrics
    metrics_payload = {
        "model_version_id": model_version_id,
        "dataset_version_id": dataset_version_id,
        "metrics": metrics,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(os.path.join(artifact_dir, "metrics.json"), "w") as f:
        json.dump(metrics_payload, f, indent=2, default=str)

    # Save calibration
    with open(os.path.join(artifact_dir, "calibration.json"), "w") as f:
        json.dump(calibration, f, indent=2, default=str)

    # Save fairness
    with open(os.path.join(artifact_dir, "fairness.json"), "w") as f:
        json.dump(fairness, f, indent=2, default=str)

    # Save SHAP summary
    with open(os.path.join(artifact_dir, "shap_summary.json"), "w") as f:
        json.dump(shap_summary, f, indent=2, default=str)

    # Save signature
    import sklearn
    signature = {
        "model_version_id": model_version_id,
        "input_features": feature_cols,
        "input_dtypes": {col: str(train_df[col].dtype) for col in feature_cols},
        "target_column": target_col,
        "model_class": type(model).__name__,
        "sklearn_version": sklearn.__version__,
        "dataset_hash": hashing.hash_file(train_path),
        "model_hash": hashing.hash_file(model_path),
        "training_timestamp": datetime.now(timezone.utc).isoformat(),
        "hyperparameters": hyperparameters,
    }
    with open(os.path.join(artifact_dir, "signature.json"), "w") as f:
        json.dump(signature, f, indent=2, default=str)

    # Save label encoders info
    encoder_info = {}
    for col, le in label_encoders.items():
        encoder_info[col] = le.classes_.tolist()
    with open(os.path.join(artifact_dir, "encoders.json"), "w") as f:
        json.dump(encoder_info, f, indent=2)

    # Save eval-set prediction distributions for drift baselines
    eval_predictions_payload["model_version_id"] = model_version_id
    with open(os.path.join(artifact_dir, "eval_predictions.json"), "w") as f:
        json.dump(eval_predictions_payload, f, indent=2, default=str)

    # Register in model registry
    registry_entry = {
        "model_version_id": model_version_id,
        "name": model_name,
        "version": version,
        "model_type": model_type,
        "dataset_version_id": dataset_version_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "draft",
        "environment": "dev",
        "content_hash": hashing.hash_file(model_path),
        "metrics_summary": metrics,
        "artifact_path": artifact_dir,
    }
    json_storage.create_item(MODELS_REGISTRY, registry_entry)

    log_event(
        actor="system",
        action="model.trained",
        resource_type="model",
        resource_id=model_version_id,
        details={
            "model_name": model_name,
            "model_type": model_type,
            "dataset_version_id": dataset_version_id,
        },
    )

    return registry_entry
