import os
from typing import Any, Dict, List

from app.config import settings
from app.storage import json_storage, hashing

POLICIES_REGISTRY = os.path.join(settings.DATA_DIR, "registries", "policies.json")

DEFAULT_POLICIES = [
    {
        "policy_id": "pol-quality-001",
        "name": "Minimum AUC",
        "gate_type": "quality",
        "condition": "metrics.auc_roc >= threshold",
        "threshold": 0.75,
        "severity": "blocking",
        "environment": "staging",
    },
    {
        "policy_id": "pol-calibration-001",
        "name": "Maximum Brier Score",
        "gate_type": "calibration",
        "condition": "calibration.brier_score <= threshold",
        "threshold": 0.25,
        "severity": "blocking",
        "environment": "staging",
    },
    {
        "policy_id": "pol-fairness-001",
        "name": "Demographic Parity Delta",
        "gate_type": "fairness",
        "condition": "fairness.demographic_parity_delta <= threshold",
        "threshold": 0.30,
        "severity": "blocking",
        "environment": "staging",
    },
    {
        "policy_id": "pol-rmse-001",
        "name": "Maximum RMSE",
        "gate_type": "rmse",
        "condition": "metrics.rmse <= threshold",
        "threshold": 50000,
        "severity": "blocking",
        "environment": "staging",
    },
    {
        "policy_id": "pol-docs-001",
        "name": "Documentation Completeness",
        "gate_type": "documentation",
        "condition": "all required artifacts present",
        "threshold": 1.0,
        "severity": "blocking",
        "environment": "staging",
    },
    {
        "policy_id": "pol-runtime-drift-001",
        "name": "Runtime Drift Threshold",
        "gate_type": "runtime_drift",
        "condition": "drift.overall_psi <= threshold",
        "threshold": 0.40,
        "severity": "warning",
        "environment": "prod",
    },
    {
        "policy_id": "pol-runtime-error-001",
        "name": "Runtime Error Rate",
        "gate_type": "runtime_error_rate",
        "condition": "slis.error_rate <= threshold",
        "threshold": 0.20,
        "severity": "warning",
        "environment": "prod",
    },
    {
        "policy_id": "pol-runtime-latency-001",
        "name": "Runtime Latency P99",
        "gate_type": "runtime_latency_p99",
        "condition": "slis.latency_p99_ms <= threshold",
        "threshold": 2000.0,
        "severity": "warning",
        "environment": "prod",
    },
]


def seed_policies():
    """Seed default policies if registry is empty."""
    existing = json_storage.load_json(POLICIES_REGISTRY)
    if not existing:
        seeded = []
        for p in DEFAULT_POLICIES:
            p_copy = dict(p)
            p_copy["content_hash"] = hashing.hash_dict(p)
            seeded.append(p_copy)
        json_storage.save_json(POLICIES_REGISTRY, seeded)
        return

    # Backfill missing content_hash and add/update defaults
    updated = False
    existing_ids = {p.get("policy_id") for p in existing}
    defaults_by_id = {p["policy_id"]: p for p in DEFAULT_POLICIES}
    for policy_id, default in defaults_by_id.items():
        if policy_id not in existing_ids:
            p_copy = dict(default)
            p_copy["content_hash"] = hashing.hash_dict(default)
            existing.append(p_copy)
            updated = True
        else:
            for p in existing:
                if p.get("policy_id") == policy_id:
                    # Normalize to default values for demo consistency
                    for k, v in default.items():
                        if p.get(k) != v:
                            p[k] = v
                            updated = True
    for p in existing:
        if "content_hash" not in p:
            p["content_hash"] = hashing.hash_dict({k: v for k, v in p.items() if k != "content_hash"})
            updated = True
    if updated:
        json_storage.save_json(POLICIES_REGISTRY, existing)


def load_policies() -> List[Dict[str, Any]]:
    """Load all policies."""
    return json_storage.load_json(POLICIES_REGISTRY)


def get_policy(policy_id: str) -> Dict[str, Any] | None:
    """Get a single policy."""
    return json_storage.find_by_id(POLICIES_REGISTRY, "policy_id", policy_id)


def update_policy(policy_id: str, updates: Dict[str, Any]) -> Dict[str, Any] | None:
    """Update a policy."""
    updated = json_storage.update_item(POLICIES_REGISTRY, "policy_id", policy_id, updates)
    if updated:
        updated["content_hash"] = hashing.hash_dict({k: v for k, v in updated.items() if k != "content_hash"})
        json_storage.update_item(POLICIES_REGISTRY, "policy_id", policy_id, {"content_hash": updated["content_hash"]})
    return updated


def save_policies(policies: List[Dict[str, Any]]):
    """Replace all policies."""
    normalized = []
    for p in policies:
        p_copy = dict(p)
        p_copy["content_hash"] = hashing.hash_dict({k: v for k, v in p_copy.items() if k != "content_hash"})
        normalized.append(p_copy)
    json_storage.save_json(POLICIES_REGISTRY, normalized)


def evaluate_policy_condition(
    condition: str,
    context: Dict[str, Any],
    threshold: float,
) -> Dict[str, Any]:
    """Evaluate a simple policy condition against a context dict."""
    if not condition:
        return {"passed": True, "message": "No condition specified"}

    if condition.strip().lower() == "all required artifacts present":
        missing = context.get("documentation", {}).get("missing", [])
        passed = len(missing) == 0
        return {
            "passed": passed,
            "message": "All required artifacts present" if passed else f"Missing: {missing}",
            "left": len(missing),
            "right": 0,
            "operator": "==",
        }

    ops = [">=", "<=", "==", ">", "<"]
    op = next((o for o in ops if o in condition), None)
    if not op:
        return {"passed": False, "message": f"Unsupported condition: {condition}"}

    left, right = [s.strip() for s in condition.split(op, 1)]

    def resolve_path(path: str) -> Any:
        cur = context
        for part in path.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return None
        return cur

    left_val = resolve_path(left)
    if right == "threshold":
        right_val = threshold
    else:
        right_val = resolve_path(right)
        if right_val is None:
            try:
                right_val = float(right)
            except ValueError:
                right_val = right

    if left_val is None:
        return {"passed": False, "message": f"Missing value for {left}"}

    try:
        if op == ">=":
            passed = left_val >= right_val
        elif op == "<=":
            passed = left_val <= right_val
        elif op == "==":
            passed = left_val == right_val
        elif op == ">":
            passed = left_val > right_val
        elif op == "<":
            passed = left_val < right_val
        else:
            passed = False
    except Exception:
        return {"passed": False, "message": f"Failed to compare {left} {op} {right}"}

    return {
        "passed": bool(passed),
        "message": f"{left} {op} {right_val}",
        "left": left_val,
        "right": right_val,
        "operator": op,
    }
