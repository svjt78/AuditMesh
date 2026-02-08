from fastapi import APIRouter, HTTPException

from app.services.replay_service import replay_run

router = APIRouter(tags=["replay"])


@router.post("/{run_id}")
def replay(run_id: str):
    """Replay a previously scored run."""
    try:
        result = replay_run(run_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result
