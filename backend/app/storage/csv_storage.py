import os
import tempfile
import threading

import fcntl

import pandas as pd

_lock = threading.Lock()


def read_csv(file_path: str) -> pd.DataFrame:
    """Read a CSV file into a DataFrame. Returns empty DataFrame if missing."""
    if not os.path.exists(file_path):
        return pd.DataFrame()
    try:
        lock_path = f"{file_path}.lock"
        with open(lock_path, "a+") as lock_file:
            fcntl.flock(lock_file, fcntl.LOCK_EX)
            try:
                return pd.read_csv(file_path)
            finally:
                fcntl.flock(lock_file, fcntl.LOCK_UN)
    except Exception:
        return pd.DataFrame()


def write_csv(file_path: str, df: pd.DataFrame) -> None:
    """Atomic write of a DataFrame to CSV via tempfile + rename."""
    with _lock:
        dir_name = os.path.dirname(file_path)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
        lock_path = f"{file_path}.lock"
        lock_file = open(lock_path, "a+")
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
        try:
            df.to_csv(tmp_path, index=False)
            os.close(fd)
            os.replace(tmp_path, file_path)
        except Exception:
            try:
                os.close(fd)
            except OSError:
                pass
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
            lock_file.close()
