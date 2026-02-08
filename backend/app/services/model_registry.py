import os
from typing import Any, Dict, List, Optional

from app.config import settings
from app.storage import json_storage

MODELS_REGISTRY = os.path.join(settings.DATA_DIR, "registries", "models.json")


def get_models(filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """List all registered models."""
    return json_storage.find_all(MODELS_REGISTRY, filters=filters)


def get_model(model_version_id: str) -> Optional[Dict[str, Any]]:
    """Get a single model entry."""
    return json_storage.find_by_id(
        MODELS_REGISTRY, "model_version_id", model_version_id
    )


def update_model_status(
    model_version_id: str, new_status: str, **extra
) -> Optional[Dict[str, Any]]:
    """Update a model's status."""
    updates = {"status": new_status}
    updates.update(extra)
    return json_storage.update_item(
        MODELS_REGISTRY, "model_version_id", model_version_id, updates
    )


def get_active_model(model_name: str = None) -> Optional[Dict[str, Any]]:
    """Get the currently active (champion) model."""
    filters = {"status": "active"}
    if model_name:
        filters["name"] = model_name
    models = json_storage.find_all(MODELS_REGISTRY, filters=filters)
    return models[0] if models else None
