import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from app.config import settings
from app.storage import hashing, jsonl_storage, json_storage
from app.services.model_registry import get_model
from app.services.audit_service import log_event
from app.services.drift_detector import get_drift_reports
from app.services.alert_service import get_retraining_recommendations

RUNS_DIR = os.path.join(settings.DATA_DIR, "runs")
APPROVALS_FILE = os.path.join(settings.DATA_DIR, "approvals", "approvals.jsonl")
AUDIT_LOG = os.path.join(settings.DATA_DIR, "audit", "audit_log.jsonl")
TEMPLATES_REGISTRY = os.path.join(settings.DATA_DIR, "registries", "evidence_templates.json")

DEFAULT_EVIDENCE_TEMPLATES = [
    {
        "template_id": "tpl-evidence-001",
        "name": "Default Evidence Pack",
        "sections": [
            "input_snapshot",
            "predictions",
            "feature_summary",
            "model_info",
            "shap_explanation",
            "monitoring_snapshot",
            "drift_state",
            "approval_records",
            "audit_trail",
            "trace",
        ],
        "version": 1,
        "environment": "prod",
    }
]


def seed_evidence_templates():
    """Seed evidence templates if registry is empty."""
    existing = json_storage.load_json(TEMPLATES_REGISTRY)
    if not existing:
        seeded = []
        for t in DEFAULT_EVIDENCE_TEMPLATES:
            t_copy = dict(t)
            t_copy["content_hash"] = hashing.hash_dict(t)
            seeded.append(t_copy)
        json_storage.save_json(TEMPLATES_REGISTRY, seeded)
        return

    updated = False
    existing_ids = {t.get("template_id") for t in existing}
    for t in DEFAULT_EVIDENCE_TEMPLATES:
        if t["template_id"] not in existing_ids:
            t_copy = dict(t)
            t_copy["content_hash"] = hashing.hash_dict(t)
            existing.append(t_copy)
            updated = True
    for t in existing:
        if "drift_state" not in t.get("sections", []):
            t["sections"] = list(t.get("sections", [])) + ["drift_state"]
            updated = True
        if "content_hash" not in t:
            t["content_hash"] = hashing.hash_dict({k: v for k, v in t.items() if k != "content_hash"})
            updated = True
    if updated:
        json_storage.save_json(TEMPLATES_REGISTRY, existing)


def get_evidence_templates() -> list:
    """List all evidence templates."""
    return json_storage.load_json(TEMPLATES_REGISTRY)


def get_evidence_template(template_id: str) -> dict | None:
    """Get a single evidence template."""
    return json_storage.find_by_id(TEMPLATES_REGISTRY, "template_id", template_id)


def generate_evidence_pack(run_id: str) -> Dict[str, Any]:
    """Generate a comprehensive evidence pack for a run."""
    run_dir = os.path.join(RUNS_DIR, run_id)
    if not os.path.exists(run_dir):
        raise FileNotFoundError(f"Run {run_id} not found")

    evidence_pack_id = f"evd-{uuid.uuid4().hex[:12]}"
    sections = {}
    individual_hashes = {}

    templates = get_evidence_templates()
    template = templates[0] if templates else None

    # Input snapshot
    inputs = _load_artifact(run_dir, "inputs.json")
    if inputs:
        sections["input_snapshot"] = inputs
        individual_hashes["input_snapshot"] = hashing.hash_dict(inputs)

    # Predictions
    predictions = _load_artifact(run_dir, "predictions.json")
    if predictions:
        sections["predictions"] = predictions
        individual_hashes["predictions"] = hashing.hash_dict(predictions)
        model_version_id = predictions.get("model_version_id")
    else:
        model_version_id = None

    # Feature summary from monitoring snapshot
    monitoring = _load_artifact(run_dir, "monitoring_snapshot.json")
    if monitoring:
        sections["feature_summary"] = monitoring.get("feature_summary", {})
        sections["monitoring_snapshot"] = {
            "latency_ms": monitoring.get("latency_ms"),
            "timestamp": monitoring.get("timestamp"),
        }
        individual_hashes["monitoring_snapshot"] = hashing.hash_dict(monitoring)

    # Model info
    if model_version_id:
        model = get_model(model_version_id)
        if model:
            sections["model_info"] = {
                "model_version_id": model_version_id,
                "name": model.get("name"),
                "version": model.get("version"),
                "model_type": model.get("model_type"),
                "content_hash": model.get("content_hash"),
                "metrics_summary": model.get("metrics_summary", {}),
            }
            individual_hashes["model_info"] = hashing.hash_dict(sections["model_info"])

    # SHAP explanation
    shap = _load_artifact(run_dir, "shap_summary.json")
    if shap:
        sections["shap_explanation"] = shap
        individual_hashes["shap_explanation"] = hashing.hash_dict(shap)

    # Approval records for this model
    if model_version_id:
        approvals = _get_approvals_for_model(model_version_id)
        sections["approval_records"] = approvals

    # Audit trail for this run
    audit_trail = _get_audit_for_resource(run_id)
    sections["audit_trail"] = audit_trail

    # Drift state summary
    drift_reports = get_drift_reports()
    latest_drift = drift_reports[0] if drift_reports else None
    if latest_drift:
        drift_state = {
            "report_id": latest_drift.get("report_id"),
            "severity": latest_drift.get("severity"),
            "overall_psi": latest_drift.get("overall_psi"),
            "composite_drift_score": latest_drift.get("composite_drift_score"),
            "prediction_drift": latest_drift.get("prediction_drift"),
            "confidence_drift": latest_drift.get("confidence_drift"),
            "diagnostics": latest_drift.get("diagnostics"),
        }
        recommendations = get_retraining_recommendations(status="pending")
        drift_state["retraining_recommendations"] = recommendations
        sections["drift_state"] = drift_state

    # Trace
    trace = _load_trace(run_dir)
    sections["trace"] = trace

    # Apply template section filter if provided
    if template and template.get("sections"):
        allowed = set(template["sections"])
        sections = {k: v for k, v in sections.items() if k in allowed}

    # Build evidence pack
    evidence_pack = {
        "evidence_pack_id": evidence_pack_id,
        "run_id": run_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "template_id": template.get("template_id") if template else None,
        "sections": sections,
        "integrity": {
            "individual_hashes": individual_hashes,
        },
    }

    # Compute overall pack hash
    evidence_pack["integrity"]["pack_hash"] = hashing.hash_dict(sections)

    # Save evidence pack
    pack_path = os.path.join(run_dir, "evidence_pack.json")
    with open(pack_path, "w") as f:
        json.dump(evidence_pack, f, indent=2, default=str)

    # Save PDF summary
    pdf_path = os.path.join(run_dir, "evidence_pack.pdf")
    _render_pdf(evidence_pack, pdf_path)

    # Save replay manifest
    replay_manifest = _create_replay_manifest(run_id, evidence_pack)
    manifest_path = os.path.join(run_dir, "replay_manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(replay_manifest, f, indent=2, default=str)

    # Audit log
    log_event(
        actor="system",
        action="evidence.generated",
        resource_type="evidence",
        resource_id=evidence_pack_id,
        details={"run_id": run_id, "pack_hash": evidence_pack["integrity"]["pack_hash"]},
    )

    return evidence_pack


def get_evidence_pack(run_id: str) -> Dict[str, Any] | None:
    """Load an existing evidence pack for a run."""
    pack_path = os.path.join(RUNS_DIR, run_id, "evidence_pack.json")
    if not os.path.exists(pack_path):
        return None
    with open(pack_path) as f:
        return json.load(f)


def _create_replay_manifest(run_id: str, evidence_pack: dict) -> dict:
    """Create a replay manifest from an evidence pack."""
    sections = evidence_pack.get("sections", {})
    predictions = sections.get("predictions", {})
    model_info = sections.get("model_info", {})
    model_artifact_path = None
    if model_info.get("model_version_id"):
        model = get_model(model_info.get("model_version_id"))
        if model:
            model_artifact_path = model.get("artifact_path")

    return {
        "manifest_id": f"rpl-{uuid.uuid4().hex[:12]}",
        "original_run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "pinned_model_version_id": model_info.get("model_version_id"),
        "pinned_input_hash": evidence_pack["integrity"]["individual_hashes"].get("input_snapshot"),
        "input_snapshot": sections.get("input_snapshot", {}),
        "expected_prediction": predictions.get("prediction", {}),
        "model_artifact_path": model_artifact_path,
    }


def _load_artifact(run_dir: str, filename: str) -> dict | None:
    path = os.path.join(run_dir, filename)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def _load_trace(run_dir: str) -> list:
    trace_path = os.path.join(run_dir, "trace.jsonl")
    return jsonl_storage.read_events(trace_path)


def _get_approvals_for_model(model_version_id: str) -> list:
    events = jsonl_storage.read_events(APPROVALS_FILE)
    return [e for e in events if e.get("model_version_id") == model_version_id]


def _get_audit_for_resource(resource_id: str) -> list:
    events = jsonl_storage.read_events(AUDIT_LOG)
    return [e for e in events if e.get("resource_id") == resource_id]


def _render_pdf(evidence_pack: dict, output_path: str) -> None:
    """Generate a simple PDF summary for the evidence pack."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except Exception:
        return

    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter
    y = height - 40

    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "AuditMesh Evidence Pack")
    y -= 20

    c.setFont("Helvetica", 10)
    c.drawString(40, y, f"Evidence Pack ID: {evidence_pack.get('evidence_pack_id')}")
    y -= 14
    c.drawString(40, y, f"Run ID: {evidence_pack.get('run_id')}")
    y -= 14
    c.drawString(40, y, f"Generated At: {evidence_pack.get('generated_at')}")
    y -= 20

    integrity = evidence_pack.get("integrity", {})
    c.drawString(40, y, f"Pack Hash: {integrity.get('pack_hash')}")
    y -= 20

    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, y, "Sections")
    y -= 16

    c.setFont("Helvetica", 10)
    for section in evidence_pack.get("sections", {}).keys():
        c.drawString(60, y, f"- {section}")
        y -= 12
        if y < 60:
            c.showPage()
            y = height - 40
            c.setFont("Helvetica", 10)

    c.showPage()
    c.save()
