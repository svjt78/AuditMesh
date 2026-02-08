import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np

from app.config import settings
from app.storage import json_storage, csv_storage, hashing
from app.services.model_registry import get_model
from app.services.dataset_service import get_dataset_schema
from app.services.audit_service import log_event
from app.services.training_service import CATEGORICAL_COLS

CONTRACTS_REGISTRY = os.path.join(settings.DATA_DIR, "registries", "model_contracts.json")
BASELINES_REGISTRY = os.path.join(settings.DATA_DIR, "registries", "baselines.json")
BASELINES_DIR = os.path.join(settings.DATA_DIR, "monitoring", "baselines")
RUNS_DIR = os.path.join(settings.DATA_DIR, "runs")


def create_model_contract(model_version_id: str, drift_policies: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Create a model contract from signature + dataset schema."""
    model = get_model(model_version_id)
    if not model:
        raise ValueError("Model not found")

    artifact_path = model.get("artifact_path", "")
    signature_path = os.path.join(artifact_path, "signature.json")
    if not os.path.exists(signature_path):
        raise FileNotFoundError("Model signature not found")

    with open(signature_path) as f:
        signature = json.load(f)

    dataset_version_id = model.get("dataset_version_id")
    schema = get_dataset_schema(dataset_version_id) if dataset_version_id else None

    features: List[Dict[str, Any]] = []
    if schema and schema.get("columns"):
        for col in schema.get("columns", []):
            name = col.get("name")
            role = "target" if name == schema.get("target_column") else col.get("type", "numeric")
            if role not in ("categorical", "integer", "float", "numeric", "target"):
                role = "numeric"
            if role in ("integer", "float"):
                role = "numeric"
            features.append({
                "name": name,
                "dtype": col.get("type", "unknown"),
                "role": role,
                "required": True,
            })
    else:
        # Fallback to signature input features
        for name in signature.get("input_features", []):
            role = "categorical" if name in CATEGORICAL_COLS else "numeric"
            features.append({
                "name": name,
                "dtype": signature.get("input_dtypes", {}).get(name, "unknown"),
                "role": role,
                "required": True,
            })

        target = signature.get("target_column")
        if target:
            features.append({
                "name": target,
                "dtype": "target",
                "role": "target",
                "required": False,
            })

    contract = {
        "contract_id": f"ctr-{uuid.uuid4().hex[:12]}",
        "model_version_id": model_version_id,
        "dataset_version_id": dataset_version_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "features": features,
        "drift_policies": drift_policies or {},
        "status": "active",
    }

    json_storage.create_item(CONTRACTS_REGISTRY, contract)
    return contract


def get_model_contract(contract_id: str) -> Optional[Dict[str, Any]]:
    return json_storage.find_by_id(CONTRACTS_REGISTRY, "contract_id", contract_id)


def get_contracts() -> List[Dict[str, Any]]:
    return json_storage.load_json(CONTRACTS_REGISTRY)


def compute_baseline_statistics(
    contract_id: str,
    source_type: str = "training",
    window_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compute baseline statistics from training data or a production window."""
    contract = get_model_contract(contract_id)
    if not contract:
        raise ValueError("Contract not found")

    model_version_id = contract["model_version_id"]
    dataset_version_id = contract.get("dataset_version_id")

    numeric_features = [f["name"] for f in contract.get("features", []) if f.get("role") == "numeric"]
    categorical_features = [f["name"] for f in contract.get("features", []) if f.get("role") == "categorical"]

    numeric_reference: Dict[str, List[float]] = {}
    categorical_reference: Dict[str, Dict[str, int]] = {}
    prediction_reference: Optional[List[float]] = None
    confidence_reference: Optional[List[float]] = None

    if source_type == "training":
        if not dataset_version_id:
            raise ValueError("Dataset version is required for training baselines")
        dataset_dir = os.path.join(settings.DATA_DIR, "datasets", dataset_version_id)
        train_path = os.path.join(dataset_dir, "train.csv")
        if not os.path.exists(train_path):
            raise FileNotFoundError("Training data not found")
        df = csv_storage.read_csv(train_path)
        for feat in numeric_features:
            if feat in df.columns:
                numeric_reference[feat] = df[feat].astype(float).values.tolist()
        for feat in categorical_features:
            if feat in df.columns:
                counts = df[feat].astype(str).value_counts().to_dict()
                categorical_reference[feat] = {str(k): int(v) for k, v in counts.items()}

        # Load eval-set prediction distributions if present
        model = get_model(model_version_id)
        if model:
            artifact_path = model.get("artifact_path", "")
            eval_path = os.path.join(artifact_path, "eval_predictions.json")
            if os.path.exists(eval_path):
                with open(eval_path) as f:
                    payload = json.load(f)
                probs = payload.get("probabilities")
                conf = payload.get("confidence")
                preds = payload.get("predictions")
                if probs:
                    prediction_reference = [float(x) for x in probs]
                elif preds:
                    prediction_reference = [float(x) for x in preds]
                if conf:
                    confidence_reference = [float(x) for x in conf]

    elif source_type == "production":
        window_type = window_config.get("window_type") if window_config else None
        window_size = window_config.get("window_size") if window_config else None
        snapshots = _load_monitoring_snapshots(window_type, window_size)

        for feat in numeric_features:
            values = [s.get("feature_summary", {}).get(feat) for s in snapshots]
            values = [v for v in values if v is not None]
            if values:
                numeric_reference[feat] = [float(v) for v in values]

        for feat in categorical_features:
            values = [s.get("raw_categorical_features", {}).get(feat) for s in snapshots]
            values = [v for v in values if v is not None]
            if values:
                counts: Dict[str, int] = {}
                for v in values:
                    key = str(v)
                    counts[key] = counts.get(key, 0) + 1
                categorical_reference[feat] = counts

        preds = [s.get("prediction", {}).get("probability") for s in snapshots]
        preds = [p for p in preds if p is not None]
        if preds:
            prediction_reference = [float(p) for p in preds]
        conf = [s.get("prediction", {}).get("confidence") for s in snapshots]
        conf = [c for c in conf if c is not None]
        if conf:
            confidence_reference = [float(c) for c in conf]

    else:
        raise ValueError("Unsupported baseline source type")

    baseline = {
        "baseline_id": f"bl-{uuid.uuid4().hex[:12]}",
        "contract_id": contract_id,
        "model_version_id": model_version_id,
        "dataset_version_id": dataset_version_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_type": source_type,
        "window_config": window_config,
        "numeric_reference": numeric_reference,
        "categorical_reference": categorical_reference,
        "prediction_reference": prediction_reference,
        "confidence_reference": confidence_reference,
        "status": "active",
    }

    os.makedirs(BASELINES_DIR, exist_ok=True)
    baseline_path = os.path.join(BASELINES_DIR, f"{baseline['baseline_id']}.json")
    with open(baseline_path, "w") as f:
        json.dump(baseline, f, indent=2, default=str)

    registry_entry = dict(baseline)
    registry_entry["content_hash"] = hashing.hash_dict(baseline)
    json_storage.create_item(BASELINES_REGISTRY, registry_entry)

    log_event(
        actor="system",
        action="baseline.computed",
        resource_type="baseline",
        resource_id=baseline["baseline_id"],
        details={
            "model_version_id": model_version_id,
            "contract_id": contract_id,
            "source_type": source_type,
        },
    )

    return baseline


def get_active_baseline(model_version_id: str) -> Optional[Dict[str, Any]]:
    baselines = json_storage.find_all(BASELINES_REGISTRY, filters={"model_version_id": model_version_id})
    if not baselines:
        return None
    baselines = sorted(baselines, key=lambda b: b.get("created_at", ""), reverse=True)
    baseline_id = baselines[0].get("baseline_id")
    baseline_path = os.path.join(BASELINES_DIR, f"{baseline_id}.json")
    if os.path.exists(baseline_path):
        with open(baseline_path) as f:
            return json.load(f)
    return baselines[0]


def get_baselines() -> List[Dict[str, Any]]:
    return json_storage.load_json(BASELINES_REGISTRY)


def _load_monitoring_snapshots(window_type: Optional[str], window_size: Optional[int]) -> List[Dict[str, Any]]:
    if not os.path.exists(RUNS_DIR):
        return []

    snapshots = []
    for run_id in os.listdir(RUNS_DIR):
        run_dir = os.path.join(RUNS_DIR, run_id)
        snapshot_path = os.path.join(run_dir, "monitoring_snapshot.json")
        if not os.path.exists(snapshot_path):
            continue
        try:
            with open(snapshot_path) as f:
                snapshots.append(json.load(f))
        except Exception:
            continue

    snapshots.sort(key=lambda s: s.get("timestamp", ""))

    if window_type == "count" and window_size:
        snapshots = snapshots[-int(window_size):]
    elif window_type == "time" and window_size:
        # window_size in minutes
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

    return snapshots
