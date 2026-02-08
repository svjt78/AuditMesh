import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.config import settings
from app.storage import jsonl_storage, hashing

AUDIT_LOG = os.path.join(settings.DATA_DIR, "audit", "audit_log.jsonl")


def log_event(
    actor: str,
    action: str,
    resource_type: str,
    resource_id: str,
    details: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """Append an immutable audit event."""
    event = {
        "event_id": f"evt-{uuid.uuid4().hex[:12]}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "actor": actor,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "details": details or {},
    }
    # Add content hash for tamper detection
    event["content_hash"] = hashing.hash_dict(event)

    jsonl_storage.append_event(AUDIT_LOG, event)
    return event


def get_events(
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    """Read audit events with optional filtering."""
    filters = {}
    if action:
        filters["action"] = action
    if resource_type:
        filters["resource_type"] = resource_type
    if resource_id:
        filters["resource_id"] = resource_id

    events = jsonl_storage.read_events(
        AUDIT_LOG,
        filters=filters if filters else None,
    )

    # Return in reverse chronological order
    events.reverse()

    # Apply pagination
    if offset > 0:
        events = events[offset:]
    if limit:
        events = events[:limit]

    return events


def count_events() -> int:
    """Count total audit events."""
    return jsonl_storage.count_events(AUDIT_LOG)
