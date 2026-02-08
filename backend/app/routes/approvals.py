from fastapi import APIRouter, HTTPException

from app.models.schemas import ApprovalAction
from app.services.approval_service import list_approvals, approve, reject

router = APIRouter(tags=["approvals"])


@router.get("")
def get_approvals(status: str = None):
    """List all approvals, optionally filtered by status."""
    return list_approvals(status=status)


@router.post("/{approval_id}/approve")
def approve_request(approval_id: str, action: ApprovalAction):
    """Approve a pending approval."""
    try:
        result = approve(approval_id, approver=action.approver, reason=action.reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result


@router.post("/{approval_id}/reject")
def reject_request(approval_id: str, action: ApprovalAction):
    """Reject a pending approval."""
    try:
        result = reject(approval_id, approver=action.approver, reason=action.reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result
