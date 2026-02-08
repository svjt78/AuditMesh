from fastapi import APIRouter, HTTPException

from app.models.schemas import DeploymentActivation
from app.services.deployment_service import activate_deployment, get_active_deployment, rollback_deployment

router = APIRouter(tags=["deployments"])


@router.post("/activate")
def activate(req: DeploymentActivation):
    """Activate a model as the champion deployment."""
    try:
        result = activate_deployment(
            model_version_id=req.model_version_id,
            challenger_id=req.challenger_id,
            challenger_traffic_pct=req.challenger_traffic_pct,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result


@router.get("/active")
def get_active():
    """Get the currently active deployment."""
    deployment = get_active_deployment()
    if not deployment:
        raise HTTPException(status_code=404, detail="No active deployment")
    return deployment


@router.post("/rollback")
def rollback():
    """Rollback to previous champion deployment."""
    try:
        result = rollback_deployment()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result
