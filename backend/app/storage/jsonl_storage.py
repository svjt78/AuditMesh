import fcntl
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def append_event(file_path: str, event: Dict[str, Any]) -> Dict[str, Any]:
    """Append a single JSON event to a JSONL file with file locking."""
    dir_name = os.path.dirname(file_path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)

    if "timestamp" not in event:
        event["timestamp"] = datetime.now(timezone.utc).isoformat()

    line = json.dumps(event, default=str) + "\n"

    with open(file_path, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)

    return event


def read_events(
    file_path: str,
    filters: Optional[Dict[str, Any]] = None,
    limit: Optional[int] = None,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    """Read all events from a JSONL file, with optional filtering and pagination."""
    if not os.path.exists(file_path):
        return []

    events = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue

            if filters:
                if not all(event.get(k) == v for k, v in filters.items()):
                    continue
            events.append(event)

    # Apply offset and limit
    if offset > 0:
        events = events[offset:]
    if limit is not None:
        events = events[:limit]

    return events


def tail_events(file_path: str, n: int = 50) -> List[Dict[str, Any]]:
    """Return the last n events from a JSONL file."""
    events = read_events(file_path)
    return events[-n:]


def count_events(
    file_path: str, filters: Optional[Dict[str, Any]] = None
) -> int:
    """Count events in a JSONL file, with optional filtering."""
    return len(read_events(file_path, filters=filters))
