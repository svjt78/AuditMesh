import json
import os
import uuid
from datetime import datetime, timezone

from app.config import settings
from app.storage import json_storage, csv_storage, hashing
from app.services.synthetic_generator import (
    create_classification_dataset,
    create_regression_dataset,
    generate_schema,
)
from app.services.audit_service import log_event

DATASETS_REGISTRY = os.path.join(settings.DATA_DIR, "registries", "datasets.json")
DATASETS_DIR = os.path.join(settings.DATA_DIR, "datasets")


def generate_dataset(
    name: str = "insurance_fraud",
    n_train: int = 5000,
    n_eval: int = 1000,
    seed: int | None = None,
) -> dict:
    """Generate a synthetic dataset, save artifacts, and register it."""
    if seed is None:
        seed = settings.SEED

    # Determine next version
    existing = json_storage.find_all(DATASETS_REGISTRY, filters={"name": name})
    version = len(existing) + 1

    dataset_version_id = f"ds-{name}-v{version}-{uuid.uuid4().hex[:8]}"
    dataset_dir = os.path.join(DATASETS_DIR, dataset_version_id)
    os.makedirs(dataset_dir, exist_ok=True)

    # Generate based on type
    if "fraud" in name or "classification" in name:
        target_column = "is_fraud"
        train_df = create_classification_dataset(n_samples=n_train, seed=seed)
        eval_df = create_classification_dataset(n_samples=n_eval, seed=seed + 1)
    else:
        target_column = "predicted_loss_amount"
        train_df = create_regression_dataset(n_samples=n_train, seed=seed)
        eval_df = create_regression_dataset(n_samples=n_eval, seed=seed + 1)

    # Save CSVs
    train_path = os.path.join(dataset_dir, "train.csv")
    eval_path = os.path.join(dataset_dir, "eval.csv")
    csv_storage.write_csv(train_path, train_df)
    csv_storage.write_csv(eval_path, eval_df)

    # Generate and save schema
    schema = generate_schema(train_df, target_column)
    schema_path = os.path.join(dataset_dir, "schema.json")
    with open(schema_path, "w") as f:
        json.dump(schema, f, indent=2, default=str)

    # Generate dataset card
    dataset_card = {
        "dataset_version_id": dataset_version_id,
        "name": name,
        "version": version,
        "description": f"Synthetic {name} dataset for MLOps demo",
        "source": "synthetic_generator",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "train_records": len(train_df),
        "eval_records": len(eval_df),
        "feature_count": len(train_df.columns) - 1,
        "target_column": target_column,
        "seed": seed,
        "statistics": {
            col: {
                "mean": float(train_df[col].mean()) if train_df[col].dtype != "object" else None,
                "std": float(train_df[col].std()) if train_df[col].dtype != "object" else None,
                "unique": int(train_df[col].nunique()),
            }
            for col in train_df.columns
        },
    }
    card_path = os.path.join(dataset_dir, "dataset_card.json")
    with open(card_path, "w") as f:
        json.dump(dataset_card, f, indent=2, default=str)

    # Register in registry
    content_hash = hashing.hash_file(train_path)
    schema_hash = hashing.hash_file(schema_path)

    registry_entry = {
        "dataset_version_id": dataset_version_id,
        "name": name,
        "version": version,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "record_count": len(train_df),
        "eval_count": len(eval_df),
        "feature_count": len(train_df.columns) - 1,
        "target_column": target_column,
        "content_hash": content_hash,
        "schema_hash": schema_hash,
        "environment": "dev",
        "status": "registered",
        "path": dataset_dir,
    }
    json_storage.create_item(DATASETS_REGISTRY, registry_entry)

    log_event(
        actor="system",
        action="dataset.generated",
        resource_type="dataset",
        resource_id=dataset_version_id,
        details={
            "name": name,
            "version": version,
            "record_count": len(train_df),
        },
    )

    return registry_entry


def get_datasets(filters: dict | None = None) -> list:
    """List all registered datasets."""
    return json_storage.find_all(DATASETS_REGISTRY, filters=filters)


def get_dataset(dataset_version_id: str) -> dict | None:
    """Get a single dataset entry."""
    return json_storage.find_by_id(
        DATASETS_REGISTRY, "dataset_version_id", dataset_version_id
    )


def get_dataset_schema(dataset_version_id: str) -> dict | None:
    """Load the schema for a dataset."""
    entry = get_dataset(dataset_version_id)
    if not entry:
        return None
    schema_path = os.path.join(entry["path"], "schema.json")
    if not os.path.exists(schema_path):
        return None
    with open(schema_path) as f:
        return json.load(f)
