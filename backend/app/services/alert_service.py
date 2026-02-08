import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.config import settings
from app.storage import jsonl_storage, json_storage, hashing

ALERTS_FILE = os.path.join(settings.DATA_DIR, "monitoring", "alerts.jsonl")
INCIDENTS_FILE = os.path.join(settings.DATA_DIR, "monitoring", "incidents.jsonl")
MONITORS_REGISTRY = os.path.join(settings.DATA_DIR, "registries", "monitors.json")
RETRAINING_FILE = os.path.join(settings.DATA_DIR, "monitoring", "retraining", "retraining_recommendations.jsonl")
RETRAINING_TRACKER = os.path.join(settings.DATA_DIR, "monitoring", "retraining", "retraining_tracker.json")

DEFAULT_MONITORS = [
    {
        "monitor_id": "mon-drift-001",
        "name": "Feature Drift Monitor",
        "metric": "psi",
        "operator": ">=",
        "threshold": 0.25,
        "severity": "critical",
        "cooldown_minutes": 60,
        "enabled": True,
    },
    {
        "monitor_id": "mon-drift-002",
        "name": "Moderate Drift Monitor",
        "metric": "psi",
        "operator": ">=",
        "threshold": 0.1,
        "severity": "warning",
        "cooldown_minutes": 60,
        "enabled": True,
    },
    {
        "monitor_id": "mon-pred-drift-001",
        "name": "Prediction Drift Monitor",
        "metric": "prediction_drift_psi",
        "operator": ">=",
        "threshold": 0.25,
        "severity": "critical",
        "cooldown_minutes": 60,
        "enabled": True,
    },
    {
        "monitor_id": "mon-pred-drift-002",
        "name": "Prediction Drift Warning",
        "metric": "prediction_drift_psi",
        "operator": ">=",
        "threshold": 0.1,
        "severity": "warning",
        "cooldown_minutes": 60,
        "enabled": True,
    },
    {
        "monitor_id": "mon-conf-drift-001",
        "name": "Confidence Drift Monitor",
        "metric": "confidence_drift_psi",
        "operator": ">=",
        "threshold": 0.2,
        "severity": "warning",
        "cooldown_minutes": 60,
        "enabled": True,
    },
    {
        "monitor_id": "mon-composite-drift-001",
        "name": "Composite Drift Monitor",
        "metric": "composite_drift_score",
        "operator": ">=",
        "threshold": 0.25,
        "severity": "critical",
        "cooldown_minutes": 60,
        "enabled": True,
    },
    {
        "monitor_id": "mon-perf-001",
        "name": "AUC Degradation Monitor",
        "metric": "auc_roc",
        "operator": "<=",
        "threshold": 0.70,
        "severity": "critical",
        "cooldown_minutes": 120,
        "enabled": True,
    },
    {
        "monitor_id": "mon-latency-001",
        "name": "Latency SLO Monitor",
        "metric": "latency_p99_ms",
        "operator": ">=",
        "threshold": 500,
        "severity": "warning",
        "cooldown_minutes": 30,
        "enabled": True,
    },
    {
        "monitor_id": "mon-dq-missing-001",
        "name": "Missing Feature Rate",
        "metric": "missing_rate",
        "operator": ">=",
        "threshold": 0.05,
        "severity": "warning",
        "cooldown_minutes": 60,
        "enabled": True,
    },
    {
        "monitor_id": "mon-dq-invalid-001",
        "name": "Invalid Feature Rate",
        "metric": "invalid_rate",
        "operator": ">=",
        "threshold": 0.02,
        "severity": "warning",
        "cooldown_minutes": 60,
        "enabled": True,
    },
    {
        "monitor_id": "mon-dq-oor-001",
        "name": "Out-of-Range Feature Rate",
        "metric": "out_of_range_rate",
        "operator": ">=",
        "threshold": 0.02,
        "severity": "warning",
        "cooldown_minutes": 60,
        "enabled": True,
    },
]


def seed_monitors():
    """Seed default monitors if registry is empty."""
    existing = json_storage.load_json(MONITORS_REGISTRY)
    if not existing:
        seeded = []
        for m in DEFAULT_MONITORS:
            m_copy = dict(m)
            m_copy["content_hash"] = hashing.hash_dict(m)
            seeded.append(m_copy)
        json_storage.save_json(MONITORS_REGISTRY, seeded)
        return

    # Backfill missing content_hash and add new defaults
    updated = False
    existing_ids = {m.get("monitor_id") for m in existing}
    for m in DEFAULT_MONITORS:
        if m["monitor_id"] not in existing_ids:
            m_copy = dict(m)
            m_copy["content_hash"] = hashing.hash_dict(m)
            existing.append(m_copy)
            updated = True
    for m in existing:
        if "content_hash" not in m:
            m["content_hash"] = hashing.hash_dict({k: v for k, v in m.items() if k != "content_hash"})
            updated = True
    if updated:
        json_storage.save_json(MONITORS_REGISTRY, existing)


def get_monitors() -> List[Dict[str, Any]]:
    """List all monitors."""
    return json_storage.load_json(MONITORS_REGISTRY)


def create_alert(
    monitor_id: str,
    severity: str,
    metric: str,
    value: float,
    threshold: float,
    message: str,
) -> Dict[str, Any]:
    """Create a new alert."""
    alert = {
        "alert_id": f"alert-{uuid.uuid4().hex[:12]}",
        "monitor_id": monitor_id,
        "severity": severity,
        "metric": metric,
        "value": value,
        "threshold": threshold,
        "message": message,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "open",
    }
    jsonl_storage.append_event(ALERTS_FILE, alert)

    # Auto-create incident for critical alerts
    if severity == "critical":
        create_incident(alert)

    return alert


def create_incident(alert: Dict[str, Any]) -> Dict[str, Any]:
    """Create an incident from a critical alert."""
    incident = {
        "incident_id": f"inc-{uuid.uuid4().hex[:12]}",
        "alert_id": alert["alert_id"],
        "severity": alert["severity"],
        "metric": alert["metric"],
        "message": alert["message"],
        "status": "open",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    jsonl_storage.append_event(INCIDENTS_FILE, incident)
    return incident


def evaluate_alert_rules(
    metrics: Dict[str, float]
) -> List[Dict[str, Any]]:
    """Evaluate all enabled monitor rules against provided metrics."""
    monitors = get_monitors()
    fired_alerts = []

    for monitor in monitors:
        if not monitor.get("enabled", True):
            continue

        metric_name = monitor["metric"]
        if metric_name not in metrics:
            continue

        value = metrics[metric_name]
        threshold = monitor["threshold"]
        operator = monitor["operator"]

        fired = False
        if operator == ">=" and value >= threshold:
            fired = True
        elif operator == "<=" and value <= threshold:
            fired = True
        elif operator == ">" and value > threshold:
            fired = True
        elif operator == "<" and value < threshold:
            fired = True

        if fired:
            alert = create_alert(
                monitor_id=monitor["monitor_id"],
                severity=monitor["severity"],
                metric=metric_name,
                value=value,
                threshold=threshold,
                message=f"{monitor['name']}: {metric_name}={value:.4f} {operator} {threshold}",
            )
            fired_alerts.append(alert)

    return fired_alerts


def get_alerts(status: Optional[str] = None) -> List[Dict[str, Any]]:
    """List all alerts."""
    filters = {"status": status} if status else None
    return jsonl_storage.read_events(ALERTS_FILE, filters=filters)


def get_incidents() -> List[Dict[str, Any]]:
    """List all incidents."""
    return jsonl_storage.read_events(INCIDENTS_FILE)


def check_retraining_trigger(
    model_version_id: str,
    severity: str,
    consecutive_threshold: int = 3,
) -> Optional[Dict[str, Any]]:
    """Create a retraining recommendation after consecutive severe drift events."""
    os.makedirs(os.path.dirname(RETRAINING_FILE), exist_ok=True)

    tracker = json_storage.load_json_obj(RETRAINING_TRACKER)
    state = tracker.get(model_version_id, {"consecutive_critical": 0})

    if severity == "severe":
        state["consecutive_critical"] = int(state.get("consecutive_critical", 0)) + 1
    else:
        state["consecutive_critical"] = 0

    state["last_severity"] = severity
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    tracker[model_version_id] = state
    json_storage.save_json_obj(RETRAINING_TRACKER, tracker)

    if state["consecutive_critical"] < consecutive_threshold:
        return None

    pending = get_retraining_recommendations(model_version_id=model_version_id, status="pending")
    if pending:
        return pending[0]

    recommendation = {
        "recommendation_id": f"rtr-{uuid.uuid4().hex[:12]}",
        "model_version_id": model_version_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "severity": severity,
        "consecutive_critical": state["consecutive_critical"],
        "status": "pending",
        "reason": "consecutive_severe_drift",
        "owner": "system",
    }
    jsonl_storage.append_event(RETRAINING_FILE, recommendation)
    return recommendation


def get_retraining_recommendations(
    model_version_id: Optional[str] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List retraining recommendations with optional filtering."""
    filters = {}
    if model_version_id:
        filters["model_version_id"] = model_version_id
    if status:
        filters["status"] = status
    return jsonl_storage.read_events(RETRAINING_FILE, filters=filters if filters else None)
