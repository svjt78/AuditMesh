import os
import random
from typing import Any, Dict, Optional

from app.config import settings
from app.services.model_registry import get_models, get_model, update_model_status
from app.services.audit_service import log_event
from app.storage import json_storage

MODELS_REGISTRY = os.path.join(settings.DATA_DIR, "registries", "models.json")
DEPLOYMENTS_FILE = os.path.join(settings.DATA_DIR, "registries", "deployments.json")


def activate_deployment(
    model_version_id: str,
    challenger_id: Optional[str] = None,
    challenger_traffic_pct: float = 0.1,
    actor: str = "system",
) -> Dict[str, Any]:
    """Activate a model as the champion deployment."""
    model = get_model(model_version_id)
    if not model:
        raise ValueError(f"Model {model_version_id} not found")
    if model["status"] not in ("prod_approved", "staging_approved", "active"):
        raise ValueError(
            f"Model must be prod_approved to activate (current: {model['status']})"
        )

    # Retire any currently active models of the same name
    active_models = get_models(filters={"status": "active", "name": model["name"]})
    previous_champion = active_models[0]["model_version_id"] if active_models else None
    for am in active_models:
        if am["model_version_id"] != model_version_id:
            update_model_status(am["model_version_id"], "retired")
            log_event(
                actor=actor,
                action="model.retired",
                resource_type="model",
                resource_id=am["model_version_id"],
                details={"replaced_by": model_version_id},
            )

    # Activate the new model
    update_model_status(model_version_id, "active", environment="prod")

    log_event(
        actor=actor,
        action="model.activated",
        resource_type="model",
        resource_id=model_version_id,
        details={"challenger_id": challenger_id},
    )

    deployment_config = {
        "champion_id": model_version_id,
        "challenger_id": challenger_id,
        "challenger_traffic_pct": challenger_traffic_pct if challenger_id else 0.0,
        "previous_champion_id": previous_champion,
        "updated_at": log_event(
            actor=actor,
            action="deployment.updated",
            resource_type="deployment",
            resource_id=model_version_id,
            details={
                "challenger_id": challenger_id,
                "challenger_traffic_pct": challenger_traffic_pct if challenger_id else 0.0,
            },
        )["timestamp"],
    }
    json_storage.save_json_obj(DEPLOYMENTS_FILE, deployment_config)

    result = {
        "model_version_id": model_version_id,
        "status": "active",
        "champion": model_version_id,
        "challenger": challenger_id,
        "challenger_traffic_pct": deployment_config["challenger_traffic_pct"],
    }

    if challenger_id:
        challenger = get_model(challenger_id)
        if challenger:
            result["challenger"] = challenger_id

    return result


def get_active_deployment(model_name: str = None) -> Optional[Dict[str, Any]]:
    """Get the currently active deployment."""
    deployment = json_storage.load_json_obj(DEPLOYMENTS_FILE)
    if deployment and deployment.get("champion_id"):
        champ = get_model(deployment["champion_id"])
        if not champ:
            return None
        result = {
            "model_version_id": champ["model_version_id"],
            "name": champ["name"],
            "version": champ["version"],
            "model_type": champ["model_type"],
            "artifact_path": champ.get("artifact_path", ""),
            "challenger_id": deployment.get("challenger_id"),
            "challenger_traffic_pct": deployment.get("challenger_traffic_pct", 0.0),
        }
        if deployment.get("challenger_id"):
            challenger = get_model(deployment["challenger_id"])
            if challenger:
                result["challenger"] = {
                    "model_version_id": challenger["model_version_id"],
                    "artifact_path": challenger.get("artifact_path", ""),
                }
        return result

    filters = {"status": "active"}
    if model_name:
        filters["name"] = model_name
    models = get_models(filters=filters)
    if not models:
        return None
    return {
        "model_version_id": models[0]["model_version_id"],
        "name": models[0]["name"],
        "version": models[0]["version"],
        "model_type": models[0]["model_type"],
        "artifact_path": models[0].get("artifact_path", ""),
    }


def choose_model_for_request(deployment: Dict[str, Any]) -> Dict[str, Any]:
    """Select champion or challenger based on traffic split."""
    challenger = deployment.get("challenger")
    pct = deployment.get("challenger_traffic_pct", 0.0)
    if challenger and pct > 0 and random.random() < pct:
        return {
            "model_version_id": challenger["model_version_id"],
            "artifact_path": challenger["artifact_path"],
            "is_challenger": True,
        }
    return {
        "model_version_id": deployment["model_version_id"],
        "artifact_path": deployment["artifact_path"],
        "is_challenger": False,
    }


def rollback_deployment(actor: str = "system") -> Dict[str, Any]:
    """Rollback to previous champion if available."""
    deployment = json_storage.load_json_obj(DEPLOYMENTS_FILE)
    prev = deployment.get("previous_champion_id") if deployment else None
    if not prev:
        raise ValueError("No previous champion available for rollback")
    return activate_deployment(model_version_id=prev, challenger_id=None, challenger_traffic_pct=0.0, actor=actor)
