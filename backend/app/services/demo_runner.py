import os
import logging
from typing import Dict, Any

from app.config import settings

logger = logging.getLogger(__name__)


def ensure_seeded():
    """Seed initial policies and monitors if registries are empty."""
    from app.services.policy_engine import seed_policies
    from app.services.alert_service import seed_monitors
    from app.services.evidence_service import seed_evidence_templates

    seed_policies()
    seed_monitors()
    seed_evidence_templates()
    logger.info("Seed data initialized")


def run_full_demo() -> Dict[str, Any]:
    """Run the full demo lifecycle: generate → train → gate → approve → deploy → score → monitor → evidence."""
    results = {}

    # Step 1: Generate dataset
    from app.services.dataset_service import generate_dataset
    dataset = generate_dataset(name="insurance_fraud", n_train=5000, n_eval=1000)
    results["dataset"] = {
        "dataset_version_id": dataset["dataset_version_id"],
        "records": dataset["record_count"],
    }

    # Step 2: Train model
    from app.services.training_service import train_model
    model = train_model(
        dataset_version_id=dataset["dataset_version_id"],
        model_name="fraud_classifier",
        model_type="gradient_boosting",
    )
    results["model"] = {
        "model_version_id": model["model_version_id"],
        "metrics": model["metrics_summary"],
    }

    # Step 3: Run gates
    from app.services.gate_engine import run_promotion_gates
    gate_results = run_promotion_gates(model["model_version_id"], "staging_approved")
    all_passed = all(g["passed"] for g in gate_results)
    results["gates"] = {
        "all_passed": all_passed,
        "results": gate_results,
    }

    # Step 4: Create and approve
    from app.services.approval_service import create_approval, approve
    approval = create_approval(
        model_version_id=model["model_version_id"],
        target_stage="staging_approved",
        requester="user:demo-requester",
        gate_results=gate_results,
    )
    if all_passed:
        approve(approval["approval_id"], approver="user:demo-reviewer")

        # Promote to prod_approved
        gate_results_prod = run_promotion_gates(model["model_version_id"], "prod_approved")
        approval_prod = create_approval(
            model_version_id=model["model_version_id"],
            target_stage="prod_approved",
            requester="user:demo-requester",
            gate_results=gate_results_prod,
        )
        approve(approval_prod["approval_id"], approver="user:demo-reviewer")

    results["approval"] = {"approval_id": approval["approval_id"], "approved": all_passed}

    # Step 5: Activate deployment
    from app.services.deployment_service import activate_deployment
    deployment = None
    if all_passed:
        try:
            deployment = activate_deployment(model["model_version_id"])
            results["deployment"] = deployment
        except Exception as e:
            results["deployment_error"] = str(e)
    else:
        results["deployment_skipped"] = True

    # Step 6: Score some cases
    from app.services.synthetic_generator import create_inference_cases
    from app.services.inference_service import score_case
    import uuid

    scored_runs = []
    if deployment:
        cases = create_inference_cases(n_cases=20, seed=settings.SEED, drift_mode=settings.DRIFT_MODE)
        for case_features in cases[:10]:
            case_id = f"demo-case-{uuid.uuid4().hex[:8]}"
            try:
                run_result = score_case(case_id, case_features)
                scored_runs.append(run_result["run_id"])
            except Exception as e:
                logger.warning(f"Failed to score case: {e}")
    else:
        results["scoring_skipped"] = True

    results["scoring"] = {"cases_scored": len(scored_runs), "run_ids": scored_runs}

    # Step 7: Run monitoring
    from app.services.monitoring_service import run_monitoring_checks
    monitoring = run_monitoring_checks()
    results["monitoring"] = {
        "runs_analyzed": monitoring.get("runs_analyzed", 0),
        "drift_severity": monitoring.get("drift", {}).get("severity") if monitoring.get("drift") else None,
        "alerts_fired": len(monitoring.get("alerts", [])),
    }

    # Step 8: Generate evidence pack for the first run
    if scored_runs:
        from app.services.evidence_service import generate_evidence_pack
        try:
            evidence = generate_evidence_pack(scored_runs[0])
            results["evidence"] = {
                "evidence_pack_id": evidence["evidence_pack_id"],
                "run_id": scored_runs[0],
                "pack_hash": evidence["integrity"]["pack_hash"],
            }
        except Exception as e:
            results["evidence"] = {"error": str(e)}

    return results
