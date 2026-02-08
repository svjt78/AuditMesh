import logging

from fastapi import APIRouter, HTTPException

from app.services.demo_runner import ensure_seeded, run_full_demo

router = APIRouter(tags=["demo"])
logger = logging.getLogger(__name__)


@router.post("/seed")
def seed():
    """Seed initial policies and monitors."""
    ensure_seeded()
    return {"status": "seeded"}


@router.post("/run-full")
def run_demo():
    """Run the full demo lifecycle end-to-end."""
    try:
        results = run_full_demo()
    except Exception as e:
        logger.exception("Demo failed")
        raise HTTPException(status_code=500, detail=f"Demo failed: {str(e)}")
    return results
