import hashlib
import json
from typing import Any, Dict


def hash_file(file_path: str) -> str:
    """Compute SHA-256 hash of a file's content."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def hash_dict(d: Dict[str, Any]) -> str:
    """Compute SHA-256 hash of a dict by serializing to canonical JSON."""
    canonical = json.dumps(d, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def hash_string(s: str) -> str:
    """Compute SHA-256 hash of a string."""
    return hashlib.sha256(s.encode("utf-8")).hexdigest()
