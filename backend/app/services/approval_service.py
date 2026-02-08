import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.config import settings
from app.storage import jsonl_storage
from app.services.model_registry import update_model_status, get_model
from app.services.audit_service import log_event

APPROVALS_FILE = os.path.join(settings.DATA_DIR, "approvals", "approvals.jsonl")

# Valid stage transitions
STAGE_TRANSITIONS = {
    "staging_approved": "draft",
    "prod_approved": "staging_approved",
}


def create_approval(
    model_version_id: str,
    target_stage: str,
    requester: str,
    gate_results: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Create a new approval request."""
    approval = {
        "approval_id": f"apr-{uuid.uuid4().hex[:12]}",
        "model_version_id": model_version_id,
        "target_stage": target_stage,
        "status": "pending",
        "requester": requester,
        "approver": None,
        "gate_results": gate_results,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "resolved_at": None,
        "reason": None,
    }
    jsonl_storage.append_event(APPROVALS_FILE, approval)
    return approval


def approve(
    approval_id: str, approver: str, reason: str = None
) -> Dict[str, Any]:
    """Approve a pending approval and transition model status."""
    approval = _find_approval(approval_id)
    if not approval:
        raise ValueError(f"Approval {approval_id} not found")
    if approval["status"] != "pending":
        raise ValueError(f"Approval {approval_id} is not pending (status: {approval['status']})")

    # Maker/checker: requester and approver should differ
    if approval["requester"] == approver:
        raise ValueError("Requester and approver must be different (maker/checker)")

    # Enforce stage transitions
    required_status = STAGE_TRANSITIONS.get(approval["target_stage"])
    if required_status:
        model = get_model(approval["model_version_id"])
        if not model or model.get("status") != required_status:
            raise ValueError(
                f"Invalid transition to {approval['target_stage']} from {model.get('status') if model else 'unknown'}"
            )

    # Update model status
    update_model_status(
        approval["model_version_id"],
        approval["target_stage"],
        environment="staging" if "staging" in approval["target_stage"] else "prod",
    )

    # Log resolution as new event
    resolution = {
        "approval_id": approval_id,
        "model_version_id": approval["model_version_id"],
        "target_stage": approval["target_stage"],
        "status": "approved",
        "requester": approval["requester"],
        "approver": approver,
        "gate_results": approval["gate_results"],
        "created_at": approval["created_at"],
        "resolved_at": datetime.now(timezone.utc).isoformat(),
        "reason": reason,
    }
    jsonl_storage.append_event(APPROVALS_FILE, resolution)

    log_event(
        actor=approver,
        action="approval.approved",
        resource_type="approval",
        resource_id=approval_id,
        details={
            "model_version_id": approval["model_version_id"],
            "target_stage": approval["target_stage"],
        },
    )

    return resolution


def reject(
    approval_id: str, approver: str, reason: str = None
) -> Dict[str, Any]:
    """Reject a pending approval."""
    approval = _find_approval(approval_id)
    if not approval:
        raise ValueError(f"Approval {approval_id} not found")
    if approval["status"] != "pending":
        raise ValueError(f"Approval {approval_id} is not pending")

    resolution = {
        "approval_id": approval_id,
        "model_version_id": approval["model_version_id"],
        "target_stage": approval["target_stage"],
        "status": "rejected",
        "requester": approval["requester"],
        "approver": approver,
        "gate_results": approval["gate_results"],
        "created_at": approval["created_at"],
        "resolved_at": datetime.now(timezone.utc).isoformat(),
        "reason": reason,
    }
    jsonl_storage.append_event(APPROVALS_FILE, resolution)

    log_event(
        actor=approver,
        action="approval.rejected",
        resource_type="approval",
        resource_id=approval_id,
        details={
            "model_version_id": approval["model_version_id"],
            "reason": reason,
        },
    )

    return resolution


def list_approvals(status: Optional[str] = None) -> List[Dict[str, Any]]:
    """List approvals, returning latest status per approval_id."""
    all_events = jsonl_storage.read_events(APPROVALS_FILE)

    # Build latest state per approval_id
    approvals_map: Dict[str, Dict] = {}
    for event in all_events:
        aid = event.get("approval_id")
        if aid:
            approvals_map[aid] = event

    approvals = list(approvals_map.values())

    if status:
        approvals = [a for a in approvals if a.get("status") == status]

    return approvals


def _find_approval(approval_id: str) -> Optional[Dict[str, Any]]:
    """Find the latest state of an approval."""
    all_events = jsonl_storage.read_events(APPROVALS_FILE)
    latest = None
    for event in all_events:
        if event.get("approval_id") == approval_id:
            latest = event
    return latest
