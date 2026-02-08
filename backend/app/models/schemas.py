from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# --- Dataset Schemas ---

class DatasetGenerateRequest(BaseModel):
    name: str = "insurance_fraud"
    n_train: int = 5000
    n_eval: int = 1000
    seed: Optional[int] = None


class DatasetRegistryEntry(BaseModel):
    dataset_version_id: str
    name: str
    version: int
    created_at: str
    record_count: int
    eval_count: int
    feature_count: int
    target_column: str
    content_hash: str
    schema_hash: str
    environment: str = "dev"
    status: str = "registered"


class DatasetGenerateResponse(BaseModel):
    dataset_version_id: str
    name: str
    version: int
    record_count: int
    eval_count: int
    feature_count: int
    path: str


# --- Model Schemas ---

class ModelRegistryEntry(BaseModel):
    model_version_id: str
    name: str
    version: int
    model_type: str
    dataset_version_id: str
    created_at: str
    status: str = "draft"  # draft | staging_approved | prod_approved | active | retired
    environment: str = "dev"
    content_hash: str
    metrics_summary: Dict[str, Any] = {}


# --- Training Schemas ---

class TrainJobRequest(BaseModel):
    dataset_version_id: str
    model_name: str = "fraud_classifier"
    model_type: str = "gradient_boosting"  # gradient_boosting | random_forest_regressor
    hyperparameters: Dict[str, Any] = {}


class TrainJobResponse(BaseModel):
    model_version_id: str
    model_name: str
    model_type: str
    dataset_version_id: str
    metrics: Dict[str, Any]
    artifact_path: str
    status: str


# --- Governance Schemas ---

class GateResult(BaseModel):
    gate_name: str
    passed: bool
    message: str
    details: Dict[str, Any] = {}


class PromotionRequest(BaseModel):
    target_stage: str  # staging_approved | prod_approved
    requester: str = "user:default"


class ApprovalRecord(BaseModel):
    approval_id: str
    model_version_id: str
    target_stage: str
    status: str = "pending"  # pending | approved | rejected
    requester: str
    approver: Optional[str] = None
    gate_results: List[Dict[str, Any]] = []
    created_at: str
    resolved_at: Optional[str] = None
    reason: Optional[str] = None


class ApprovalAction(BaseModel):
    approver: str = "user:reviewer"
    reason: Optional[str] = None


class AuditEvent(BaseModel):
    event_id: str
    timestamp: str
    actor: str
    action: str
    resource_type: str
    resource_id: str
    details: Dict[str, Any] = {}
    content_hash: Optional[str] = None


# --- Inference Schemas ---

class CaseCreateRequest(BaseModel):
    features: Dict[str, Any]


class CaseCreateResponse(BaseModel):
    case_id: str
    created_at: str


class RunResponse(BaseModel):
    run_id: str
    case_id: str
    model_version_id: str
    prediction: Dict[str, Any]
    shap_top_features: List[Dict[str, Any]] = []
    trace_path: str


class DeploymentActivation(BaseModel):
    model_version_id: str
    challenger_id: Optional[str] = None
    challenger_traffic_pct: float = 0.1


# --- Monitoring Schemas ---

class DriftReport(BaseModel):
    report_id: str
    model_version_id: str
    computed_at: str
    overall_psi: float
    severity: str  # none | moderate | severe
    feature_scores: List[Dict[str, Any]]
    categorical_scores: Optional[List[Dict[str, Any]]] = None
    prediction_drift: Optional[Dict[str, Any]] = None
    confidence_drift: Optional[Dict[str, Any]] = None
    composite_drift_score: Optional[float] = None
    window_config: Optional[Dict[str, Any]] = None
    diagnostics: Optional[Dict[str, Any]] = None


class FeatureContract(BaseModel):
    name: str
    dtype: str
    role: str  # numeric | categorical | target
    required: bool = True


class ModelContract(BaseModel):
    contract_id: str
    model_version_id: str
    dataset_version_id: Optional[str] = None
    created_at: str
    features: List[FeatureContract]
    drift_policies: Dict[str, Any] = {}
    status: str = "active"


class BaselineStatistics(BaseModel):
    baseline_id: str
    contract_id: str
    model_version_id: str
    dataset_version_id: Optional[str] = None
    created_at: str
    source_type: str  # training | production
    window_config: Optional[Dict[str, Any]] = None
    numeric_reference: Dict[str, List[float]] = {}
    categorical_reference: Dict[str, Dict[str, int]] = {}
    prediction_reference: Optional[List[float]] = None
    confidence_reference: Optional[List[float]] = None
    status: str = "active"


class WindowConfig(BaseModel):
    window_type: str  # count | time
    window_size: int


class RetrainingRecommendation(BaseModel):
    recommendation_id: str
    model_version_id: str
    created_at: str
    severity: str
    consecutive_critical: int
    status: str = "pending"  # pending | accepted | dismissed | completed
    notes: Optional[str] = None


class LabelIngestRequest(BaseModel):
    labels: List[Dict[str, Any]]  # [{case_id, actual_label, label_timestamp}]


class ContractCreateRequest(BaseModel):
    model_version_id: str
    drift_policies: Dict[str, Any] = {}


class BaselineComputeRequest(BaseModel):
    source_type: str = "training"  # training | production
    window_config: Optional[Dict[str, Any]] = None


class WindowedCheckRequest(BaseModel):
    window_type: str  # count | time
    window_size: int


class Alert(BaseModel):
    alert_id: str
    monitor_id: str
    severity: str  # info | warning | critical
    metric: str
    value: float
    threshold: float
    message: str
    created_at: str
    status: str = "open"  # open | acknowledged | resolved


# --- Evidence Schemas ---

class EvidencePackResponse(BaseModel):
    evidence_pack_id: str
    run_id: str
    generated_at: str
    sections: Dict[str, Any]
    integrity: Dict[str, Any]


class ReplayResponse(BaseModel):
    replayed: bool
    match: bool
    original_run_id: str
    replay_run_id: str
    original_prediction: Dict[str, Any]
    replayed_prediction: Dict[str, Any]
