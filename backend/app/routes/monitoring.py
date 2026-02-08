from fastapi import APIRouter, HTTPException

from app.services.monitoring_service import run_monitoring_checks, run_monitoring_checks_windowed
from app.services.drift_detector import get_drift_reports, get_drift_report
from app.services.performance_tracker import get_performance_reports
from app.services.alert_service import get_alerts, get_incidents, get_monitors, get_retraining_recommendations
from app.services.sli_service import compute_slis
from app.services.baseline_service import (
    create_model_contract,
    get_contracts,
    get_model_contract,
    compute_baseline_statistics,
    get_baselines,
)
from app.models.schemas import ContractCreateRequest, BaselineComputeRequest, WindowedCheckRequest

router = APIRouter(tags=["monitoring"])


@router.get("/alerts")
def list_alerts(status: str = None):
    """List all alerts."""
    return get_alerts(status=status)


@router.get("/drift")
def list_drift_reports():
    """List all drift reports."""
    return get_drift_reports()


@router.get("/performance")
def list_performance_reports():
    """List all performance reports."""
    return get_performance_reports()


@router.get("/slis")
def get_slis():
    """Get current operational SLIs/SLOs."""
    return compute_slis()


@router.get("/incidents")
def list_incidents():
    """List all incidents."""
    return get_incidents()


@router.get("/monitors")
def list_monitors():
    """List all configured monitors."""
    return get_monitors()


@router.post("/check")
def run_checks():
    """Run all monitoring checks against recent runs."""
    return run_monitoring_checks()


@router.post("/check/windowed")
def run_checks_windowed(req: WindowedCheckRequest):
    """Run monitoring checks with explicit window config."""
    return run_monitoring_checks_windowed(req.window_type, req.window_size)


@router.post("/contracts")
def create_contract(req: ContractCreateRequest):
    """Create a model contract."""
    return create_model_contract(req.model_version_id, drift_policies=req.drift_policies)


@router.get("/contracts")
def list_contracts():
    """List all model contracts."""
    return get_contracts()


@router.get("/contracts/{contract_id}")
def get_contract(contract_id: str):
    """Get a single model contract."""
    contract = get_model_contract(contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    return contract


@router.post("/baselines/{contract_id}")
def compute_baseline(contract_id: str, req: BaselineComputeRequest):
    """Compute a baseline for a contract."""
    return compute_baseline_statistics(contract_id, req.source_type, req.window_config)


@router.get("/baselines")
def list_baselines():
    """List all baselines."""
    return get_baselines()


@router.get("/retraining")
def list_retraining_recommendations(model_version_id: str = None, status: str = None):
    """List retraining recommendations."""
    return get_retraining_recommendations(model_version_id=model_version_id, status=status)


@router.get("/diagnostics/{report_id}")
def get_drift_diagnostics(report_id: str):
    """Get diagnostics for a drift report."""
    report = get_drift_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Drift report not found")
    return report.get("diagnostics", {})
