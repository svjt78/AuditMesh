from fastapi import APIRouter, HTTPException

from app.services.evidence_service import generate_evidence_pack, get_evidence_pack

router = APIRouter(tags=["evidence"])


@router.post("/{run_id}/generate")
def generate_evidence(run_id: str):
    """Generate an evidence pack for a run."""
    try:
        pack = generate_evidence_pack(run_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return pack


@router.get("/{run_id}")
def get_evidence(run_id: str):
    """Get an existing evidence pack for a run."""
    pack = get_evidence_pack(run_id)
    if not pack:
        raise HTTPException(status_code=404, detail="Evidence pack not found")
    return pack
