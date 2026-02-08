import os
import uuid
import time
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.storage import jsonl_storage


def create_trace(run_dir: str) -> str:
    """Create a trace file for a run and return its path."""
    trace_path = os.path.join(run_dir, "trace.jsonl")
    return trace_path


def append_trace_event(
    trace_path: str,
    step: str,
    details: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """Append a trace event to the run's trace file."""
    event = {
        "event_id": f"trc-{uuid.uuid4().hex[:8]}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "step": step,
        "details": details or {},
    }
    jsonl_storage.append_event(trace_path, event)
    return event


def get_trace(run_id: str, runs_dir: str) -> List[Dict[str, Any]]:
    """Get all trace events for a run."""
    trace_path = os.path.join(runs_dir, run_id, "trace.jsonl")
    return jsonl_storage.read_events(trace_path)
