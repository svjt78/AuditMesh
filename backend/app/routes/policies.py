from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List

from app.services.policy_engine import load_policies, get_policy, update_policy, save_policies

router = APIRouter(tags=["policies"])


@router.get("/policies")
def list_policies():
    """List all policies."""
    return load_policies()


@router.get("/policies/{policy_id}")
def get_policy_detail(policy_id: str):
    """Get a single policy."""
    policy = get_policy(policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return policy


@router.put("/policies/{policy_id}")
def update_policy_detail(policy_id: str, updates: Dict[str, Any]):
    """Update a policy."""
    result = update_policy(policy_id, updates)
    if not result:
        raise HTTPException(status_code=404, detail="Policy not found")
    return result


@router.put("/policies")
def replace_all_policies(policies: List[Dict[str, Any]]):
    """Replace all policies."""
    save_policies(policies)
    return {"status": "ok", "count": len(policies)}
