import json
import os
from typing import Any, Dict, List

from app.config import settings
from app.services.model_registry import get_model
from app.services.policy_engine import load_policies, evaluate_policy_condition

ARTIFACTS_DIR = os.path.join(settings.DATA_DIR, "artifacts", "models")


def run_promotion_gates(
    model_version_id: str, target_stage: str
) -> List[Dict[str, Any]]:
    """Run all promotion gates against a model version."""
    model = get_model(model_version_id)
    if not model:
        return [{"gate_name": "model_exists", "passed": False, "message": "Model not found", "details": {}}]

    artifact_path = model.get("artifact_path", "")
    results = []

    # Load artifacts
    metrics = _load_artifact(artifact_path, "metrics.json")
    calibration = _load_artifact(artifact_path, "calibration.json")
    fairness = _load_artifact(artifact_path, "fairness.json")
    signature = _load_artifact(artifact_path, "signature.json")

    # Load policies
    policies = load_policies()
    target_env = "staging" if "staging" in target_stage else "prod"

    # Gate 1: Documentation completeness
    required_files = ["metrics.json", "calibration.json", "fairness.json", "signature.json"]
    missing = [f for f in required_files if not os.path.exists(os.path.join(artifact_path, f))]
    results.append(_evaluate_gate_policies(
        policies=policies,
        gate_type="documentation",
        context={"documentation": {"missing": missing, "required": required_files}},
        target_env=target_env,
        fallback_passed=len(missing) == 0,
        fallback_message="All required artifacts present" if not missing else f"Missing: {missing}",
        fallback_details={"required": required_files, "missing": missing},
    ))

    # Gate 2: Schema validation
    if signature:
        has_features = bool(signature.get("input_features"))
        has_target = bool(signature.get("target_column"))
        results.append(_evaluate_gate_policies(
            policies=policies,
            gate_type="schema",
            context={"signature": signature},
            target_env=target_env,
            fallback_passed=has_features and has_target,
            fallback_message="Schema validated" if (has_features and has_target) else "Invalid schema",
            fallback_details={
                "feature_count": len(signature.get("input_features", [])),
                "target_column": signature.get("target_column"),
            },
        ))
    else:
        results.append({
            "gate_name": "schema",
            "passed": False,
            "message": "Signature not found",
            "details": {},
        })

    # Gate 3: Quality thresholds
    quality_threshold = _get_policy_threshold(policies, "quality", 0.75)
    if metrics and metrics.get("metrics"):
        m = metrics["metrics"]
        auc = m.get("auc_roc")
        if auc is not None:
            results.append(_evaluate_gate_policies(
                policies=policies,
                gate_type="quality",
                context={"metrics": m},
                target_env=target_env,
                fallback_passed=auc >= quality_threshold,
                fallback_message=f"AUC={auc:.4f} {'>=':s} {quality_threshold}" if auc >= quality_threshold else f"AUC={auc:.4f} < {quality_threshold}",
                fallback_details={"auc_roc": auc, "threshold": quality_threshold},
            ))
        else:
            # Regression - check RMSE
            rmse = m.get("rmse")
            rmse_threshold = _get_policy_threshold(policies, "rmse", 50000)
            if rmse is not None:
                results.append(_evaluate_gate_policies(
                    policies=policies,
                    gate_type="rmse",
                    context={"metrics": m},
                    target_env=target_env,
                    fallback_passed=rmse <= rmse_threshold,
                    fallback_message=f"RMSE={rmse:.2f} {'<=':s} {rmse_threshold}" if rmse <= rmse_threshold else f"RMSE={rmse:.2f} > {rmse_threshold}",
                    fallback_details={"rmse": rmse, "threshold": rmse_threshold},
                ))
    else:
        results.append({
            "gate_name": "quality",
            "passed": False,
            "message": "Metrics not found",
            "details": {},
        })

    # Gate 4: Calibration
    cal_threshold = _get_policy_threshold(policies, "calibration", 0.15)
    if calibration and not calibration.get("not_applicable"):
        brier = calibration.get("brier_score", 1.0)
        results.append(_evaluate_gate_policies(
            policies=policies,
            gate_type="calibration",
            context={"calibration": calibration},
            target_env=target_env,
            fallback_passed=brier <= cal_threshold,
            fallback_message=f"Brier={brier:.4f} {'<=':s} {cal_threshold}" if brier <= cal_threshold else f"Brier={brier:.4f} > {cal_threshold}",
            fallback_details={"brier_score": brier, "threshold": cal_threshold},
        ))
    else:
        results.append({
            "gate_name": "calibration",
            "passed": True,
            "message": "Calibration not applicable (regression)",
            "details": {},
        })

    # Gate 5: Fairness
    fairness_threshold = _get_policy_threshold(policies, "fairness", 0.15)
    if fairness and not fairness.get("not_applicable"):
        dp_delta = fairness.get("demographic_parity_delta", 1.0)
        results.append(_evaluate_gate_policies(
            policies=policies,
            gate_type="fairness",
            context={"fairness": fairness},
            target_env=target_env,
            fallback_passed=dp_delta <= fairness_threshold,
            fallback_message=f"DP delta={dp_delta:.4f} {'<=':s} {fairness_threshold}" if dp_delta <= fairness_threshold else f"DP delta={dp_delta:.4f} > {fairness_threshold}",
            fallback_details={"demographic_parity_delta": dp_delta, "threshold": fairness_threshold},
        ))
    else:
        results.append({
            "gate_name": "fairness",
            "passed": True,
            "message": "Fairness not applicable (regression)",
            "details": {},
        })

    return results


def _load_artifact(artifact_path: str, filename: str) -> dict | None:
    """Load a JSON artifact from the model directory."""
    path = os.path.join(artifact_path, filename)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def _get_policy_threshold(policies: list, gate_type: str, default: float) -> float:
    """Get threshold from policies or return default."""
    for p in policies:
        if p.get("gate_type") == gate_type:
            return p.get("threshold", default)
    return default


def _evaluate_gate_policies(
    policies: list,
    gate_type: str,
    context: Dict[str, Any],
    target_env: str,
    fallback_passed: bool,
    fallback_message: str,
    fallback_details: Dict[str, Any],
) -> Dict[str, Any]:
    """Evaluate policies for a gate type, with fallback if none exist."""
    gate_policies = [
        p for p in policies
        if p.get("gate_type") == gate_type
        and (p.get("environment") in (None, "", target_env))
    ]

    if not gate_policies:
        return {
            "gate_name": gate_type,
            "passed": fallback_passed,
            "message": fallback_message,
            "details": fallback_details,
        }

    policy_results = []
    passed_all = True
    for p in gate_policies:
        eval_result = evaluate_policy_condition(
            p.get("condition", ""),
            context,
            p.get("threshold"),
        )
        policy_results.append({
            "policy_id": p.get("policy_id"),
            "name": p.get("name"),
            "severity": p.get("severity", "blocking"),
            "passed": eval_result.get("passed", False),
            "message": eval_result.get("message", ""),
            "details": {
                "left": eval_result.get("left"),
                "right": eval_result.get("right"),
                "operator": eval_result.get("operator"),
            },
        })
        if p.get("severity", "blocking") == "blocking" and not eval_result.get("passed", False):
            passed_all = False

    return {
        "gate_name": gate_type,
        "passed": passed_all,
        "message": "Policies evaluated",
        "details": {"policy_results": policy_results},
    }


def run_runtime_gates(context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Evaluate runtime policy gates against current monitoring context."""
    policies = load_policies()
    target_env = "prod"

    runtime_gate_types = [
        "runtime_drift",
        "runtime_error_rate",
        "runtime_latency_p99",
    ]

    results = []
    for gate_type in runtime_gate_types:
        gate_policies = [
            p for p in policies
            if p.get("gate_type") == gate_type
            and (p.get("environment") in (None, "", target_env))
        ]
        if not gate_policies:
            results.append({
                "gate_name": gate_type,
                "passed": True,
                "message": "No runtime policies configured",
                "details": {},
            })
            continue

        policy_results = []
        passed_all = True
        for p in gate_policies:
            eval_result = evaluate_policy_condition(
                p.get("condition", ""),
                context,
                p.get("threshold"),
            )
            policy_results.append({
                "policy_id": p.get("policy_id"),
                "name": p.get("name"),
                "severity": p.get("severity", "blocking"),
                "passed": eval_result.get("passed", False),
                "message": eval_result.get("message", ""),
                "details": {
                    "left": eval_result.get("left"),
                    "right": eval_result.get("right"),
                    "operator": eval_result.get("operator"),
                },
            })
            if p.get("severity", "blocking") == "blocking" and not eval_result.get("passed", False):
                passed_all = False

        results.append({
            "gate_name": gate_type,
            "passed": passed_all,
            "message": "Policies evaluated",
            "details": {"policy_results": policy_results},
        })

    return results
