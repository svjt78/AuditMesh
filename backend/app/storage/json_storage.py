import json
import os
import tempfile
import threading
from typing import Any, Dict, List, Optional

import fcntl

_lock = threading.Lock()


def _lock_path(file_path: str) -> str:
    return f"{file_path}.lock"


def _acquire_file_lock(lock_path: str):
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    lock_file = open(lock_path, "a+")
    fcntl.flock(lock_file, fcntl.LOCK_EX)
    return lock_file


def load_json(file_path: str) -> List[Dict[str, Any]]:
    """Load a JSON file and return a list of dicts. Returns [] if file is missing."""
    with _lock:
        if not os.path.exists(file_path):
            return []
        try:
            lock_file = _acquire_file_lock(_lock_path(file_path))
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            finally:
                fcntl.flock(lock_file, fcntl.LOCK_UN)
                lock_file.close()
            if isinstance(data, list):
                return data
            return []
        except (json.JSONDecodeError, IOError):
            return []


def save_json(file_path: str, data: List[Dict[str, Any]]) -> None:
    """Atomic write via tempfile + rename."""
    with _lock:
        dir_name = os.path.dirname(file_path)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
        lock_file = _acquire_file_lock(_lock_path(file_path))
        fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
            os.replace(tmp_path, file_path)
        except Exception:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
            lock_file.close()


def load_json_obj(file_path: str) -> Dict[str, Any]:
    """Load a JSON file and return a dict. Returns {} if file is missing."""
    with _lock:
        if not os.path.exists(file_path):
            return {}
        try:
            lock_file = _acquire_file_lock(_lock_path(file_path))
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            finally:
                fcntl.flock(lock_file, fcntl.LOCK_UN)
                lock_file.close()
            if isinstance(data, dict):
                return data
            return {}
        except (json.JSONDecodeError, IOError):
            return {}


def save_json_obj(file_path: str, data: Dict[str, Any]) -> None:
    """Atomic write for a JSON object via tempfile + rename."""
    with _lock:
        dir_name = os.path.dirname(file_path)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
        lock_file = _acquire_file_lock(_lock_path(file_path))
        fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
            os.replace(tmp_path, file_path)
        except Exception:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
            lock_file.close()


def find_by_id(
    file_path: str, id_field: str, id_value: str
) -> Optional[Dict[str, Any]]:
    """Find a single item by its ID field."""
    items = load_json(file_path)
    for item in items:
        if item.get(id_field) == id_value:
            return item
    return None


def find_all(
    file_path: str, filters: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """Return all items, optionally filtered by key-value pairs."""
    items = load_json(file_path)
    if not filters:
        return items
    result = []
    for item in items:
        if all(item.get(k) == v for k, v in filters.items()):
            result.append(item)
    return result


def create_item(file_path: str, item: Dict[str, Any]) -> Dict[str, Any]:
    """Append an item to the JSON array and save."""
    items = load_json(file_path)
    items.append(item)
    save_json(file_path, items)
    return item


def update_item(
    file_path: str, id_field: str, id_value: str, updates: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """Update a matching item. Returns updated item or None."""
    items = load_json(file_path)
    updated = None
    for i, item in enumerate(items):
        if item.get(id_field) == id_value:
            items[i].update(updates)
            updated = items[i]
            break
    if updated is not None:
        save_json(file_path, items)
    return updated


def delete_item(
    file_path: str, id_field: str, id_value: str
) -> Optional[Dict[str, Any]]:
    """Remove matching item. Returns deleted item or None."""
    items = load_json(file_path)
    deleted = None
    new_items = []
    for item in items:
        if item.get(id_field) == id_value and deleted is None:
            deleted = item
        else:
            new_items.append(item)
    if deleted is not None:
        save_json(file_path, new_items)
    return deleted
