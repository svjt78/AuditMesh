import json
import os
from typing import Any, Dict, List

import numpy as np

from app.config import settings
from app.storage import jsonl_storage

RUNS_DIR = os.path.join(settings.DATA_DIR, "runs")


def compute_slis() -> Dict[str, Any]:
    """Compute operational SLIs from recent run traces."""
    latencies = []
    error_count = 0
    total_runs = 0

    if not os.path.exists(RUNS_DIR):
        return _empty_slis()

    for run_id in os.listdir(RUNS_DIR):
        run_dir = os.path.join(RUNS_DIR, run_id)
        if not os.path.isdir(run_dir):
            continue

        snapshot_path = os.path.join(run_dir, "monitoring_snapshot.json")
        if os.path.exists(snapshot_path):
            total_runs += 1
            try:
                with open(snapshot_path) as f:
                    snapshot = json.load(f)
                latency = snapshot.get("latency_ms", 0)
                latencies.append(latency)
            except Exception:
                error_count += 1
        else:
            total_runs += 1
            error_count += 1

    if not latencies:
        return _empty_slis()

    latencies_arr = np.array(latencies)

    slis = {
        "latency_p50_ms": float(np.percentile(latencies_arr, 50)),
        "latency_p95_ms": float(np.percentile(latencies_arr, 95)),
        "latency_p99_ms": float(np.percentile(latencies_arr, 99)),
        "latency_mean_ms": float(np.mean(latencies_arr)),
        "error_rate": float(error_count / total_runs) if total_runs > 0 else 0.0,
        "throughput_total": total_runs,
        "total_runs": total_runs,
    }

    # SLO compliance
    slos = {
        "latency_p99_slo": 500.0,
        "latency_p99_compliant": slis["latency_p99_ms"] < 500.0,
        "error_rate_slo": 0.01,
        "error_rate_compliant": slis["error_rate"] < 0.01,
    }

    return {"slis": slis, "slos": slos}


def _empty_slis() -> Dict[str, Any]:
    return {
        "slis": {
            "latency_p50_ms": 0.0,
            "latency_p95_ms": 0.0,
            "latency_p99_ms": 0.0,
            "latency_mean_ms": 0.0,
            "error_rate": 0.0,
            "throughput_total": 0,
            "total_runs": 0,
        },
        "slos": {
            "latency_p99_slo": 500.0,
            "latency_p99_compliant": True,
            "error_rate_slo": 0.01,
            "error_rate_compliant": True,
        },
    }
