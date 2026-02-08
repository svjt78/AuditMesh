from fastapi import APIRouter

from app.services.audit_service import get_events, count_events

router = APIRouter(tags=["audit"])


@router.get("/events")
def list_audit_events(
    action: str = None,
    resource_type: str = None,
    resource_id: str = None,
    limit: int = 100,
    offset: int = 0,
):
    """List audit events with optional filtering."""
    events = get_events(
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        limit=limit,
        offset=offset,
    )
    return {
        "events": events,
        "total": count_events(),
        "limit": limit,
        "offset": offset,
    }
