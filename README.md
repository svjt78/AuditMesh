# AuditMesh - MLOps, Model Monitoring & Governance Platform

Production-grade demo platform demonstrating governed ML operations with automated promotion gates, continuous monitoring, filesystem-backed audit trails, and regulator-ready evidence packs — without relying on a database.

**~5,500 lines of Python backend + ~2,200 lines of TypeScript frontend** delivering a complete end-to-end ML lifecycle management system.

## Quick Start

```bash
docker compose up --build
```

| Service    | URL                          |
|------------|------------------------------|
| Frontend   | http://localhost:3024        |
| Backend API| http://localhost:8024        |
| API Docs   | http://localhost:8024/docs   |
| Prometheus | http://localhost:9090        |
| Grafana    | http://localhost:3001        |

To run the full end-to-end lifecycle demo in one shot:

```bash
curl -X POST http://localhost:8024/demo/run-full
```

## Architecture

- **Backend**: FastAPI (Python 3.11) — MLOps engine, governance, monitoring
- **Frontend**: Next.js 14 (TypeScript, React 18) — operational console
- **Storage**: JSON / JSONL / CSV files with atomic writes and file locking (no database)
- **Observability**: Prometheus + Grafana
- **ML Libraries**: scikit-learn, SHAP, pandas, numpy, joblib
- **Containerization**: Docker Compose with hot reload support

### Design Principles

- Control Plane vs Data Plane separation
- Registry-driven lifecycle management
- Policy-as-code gates with environment scoping
- Event-driven orchestration
- Immutable append-only audit logs (JSONL)
- Replayable decisions with pinned inputs and models
- Atomic file operations with cross-process file locking
- SHA-256 integrity hashing on all artifacts

## Core Capabilities

### MLOps

- **Dataset Management**: Synthetic data generation with seeded generators (insurance fraud classification, loss amount regression), 15+ features, schema tracking, dataset cards, and versioning
- **Training Pipeline**: GradientBoosting / RandomForest, automatic feature engineering, metrics computation (AUC-ROC, precision, recall, F1, RMSE), calibration analysis, fairness computation, and SHAP feature importance
- **Model Registry**: 5-stage lifecycle (Draft → Staging Approved → Prod Approved → Active → Retired), version tracking with content hashing, model signatures, and artifact storage
- **Experiment Tracking**: Training run history with metrics comparison, dataset lineage, and hyperparameter storage
- **Champion/Challenger Deployment**: Activate models as champion with optional challenger traffic routing (canary deployments)

### Promotion Gates & Governance

- **Automated Gate Engine**: Documentation, schema, quality (AUC threshold), calibration (ECE bounds), and fairness (demographic parity) gates evaluated as policy-as-code
- **Maker/Checker Approval Workflow**: Two-person approval requirement with gate result attachment, approval/rejection with reason logging
- **Policy-as-Code**: Governance rules evaluated at promotion and runtime with environment scoping (staging/prod)
- **Immutable Audit Trail**: Append-only event logging capturing action, actor, resource, timestamp, and content hash for every governance action
- **Evidence Packs**: Regulator-ready comprehensive proof of decision with input snapshot, features, model info, predictions, SHAP explanations, monitoring state, drift analysis, approvals, audit trail, and integrity hashing — available as JSON or PDF
- **Replay Service**: Re-execute inference with pinned model version and inputs to verify decision consistency

### Model Monitoring

- **Data Quality**: Missingness detection, type validation, and range validation against schema
- **Performance Tracking**: Delayed label ingestion, AUC tracking over time, and performance degradation detection
- **SLI/SLO Monitoring**: Latency (p50, p95, p99), error rate, and throughput tracking with configurable thresholds
- **Alerting & Incidents**: Rule-based alert evaluation with severity levels (info/warning/critical), status tracking (open/acknowledged/resolved), and incident management workflow

### Advanced Drift Detection

- **Numeric Feature Drift**: PSI (Population Stability Index) with severity classification and KS (Kolmogorov-Smirnov) test for statistical significance
- **Categorical Feature Drift**: Frequency distribution tracking, chi-square test, and new/missing category detection
- **Prediction Drift**: Output distribution and prediction probability shift detection
- **Confidence Drift**: Model confidence score distribution shift detection
- **Composite Drift Scoring**: Weighted average across numeric (40%), categorical (30%), and prediction (30%) drift with severity classification (Normal / Warning / Critical)
- **Baseline Management**: Model contracts with feature definitions, baseline statistics computed from training data, and rolling window support (time/count-based)
- **Drift Diagnostics**: Top-5 drifting features ranking, drift-quality correlation, performance degradation correlation, and root cause hints (pipeline issue vs population shift)
- **Retraining Triggers**: Consecutive critical drift detection with configurable threshold, retraining recommendations with lifecycle tracking (pending/accepted/dismissed/completed)
- **Drift Event Governance**: All drift events logged to audit trail and included in evidence packs

### Per-Run Artifacts

Every scoring run generates a complete artifact set:

| Artifact                   | Description                              |
|----------------------------|------------------------------------------|
| `trace.jsonl`              | Step-by-step execution timeline          |
| `inputs.json`              | Raw input features                       |
| `features.csv`             | Engineered features                      |
| `predictions.json`         | Model predictions and probabilities      |
| `shap_summary.json`        | Top features and SHAP values             |
| `monitoring_snapshot.json`  | Input statistics for drift detection     |
| `evidence_pack.json`       | Complete evidence for audit/compliance   |
| `evidence_pack.pdf`        | Regulator-ready formatted report         |

## Storage Model

All state is persisted to disk under a `/data` volume using JSON/JSONL/CSV with atomic writes and file locking:

```
/data/
  registries/
    models.json              # Model versions and lifecycle status
    datasets.json            # Dataset metadata and versioning
    monitors.json            # Alert rule definitions
    policies.json            # Governance policy definitions
    evidence_templates.json  # Evidence pack templates
    model_contracts.json     # Feature contracts for drift baselines
  approvals/
    approvals.jsonl          # Append-only approval events
  audit/
    audit_log.jsonl          # Immutable event trail
  runs/<run_id>/
    trace.jsonl              # Execution trace
    inputs.json              # Raw features
    features.csv             # Engineered features
    predictions.json         # Model predictions
    shap_summary.json        # Feature importance
    monitoring_snapshot.json # Drift detection snapshot
    evidence_pack.json       # Complete evidence
    evidence_pack.pdf        # Formatted report
  datasets/<id>/
    train.csv                # Training data
    eval.csv                 # Evaluation data
    schema.json              # Feature schema
    dataset_card.json        # Dataset metadata
  artifacts/models/<id>/
    model.joblib             # Serialized model
    metrics.json             # AUC, precision, recall, F1, RMSE
    fairness.json            # Demographic parity deltas
    calibration.json         # ECE, MCE, Brier score
    signature.json           # Feature list, target, metadata
  monitoring/
    drift/                   # Drift reports
    performance/             # Performance timeseries
    baselines/               # Baseline statistics
    retraining/              # Retraining recommendations
    alerts.jsonl             # Alert records
```

## API Overview

### Control Plane

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/registry/datasets/generate` | Generate synthetic dataset |
| GET | `/registry/datasets` | List datasets |
| POST | `/train/jobs` | Train model |
| GET | `/registry/models` | List models |
| GET | `/registry/models/{id}` | Model details |
| POST | `/registry/models/{id}/request-promotion` | Request promotion |
| GET/PUT | `/registry/policies` | Manage governance policies |
| GET | `/registry/monitors` | List monitors |
| POST | `/deployments/activate` | Activate model |
| GET | `/approvals` | List approvals |
| POST | `/approvals/{id}/approve` | Approve promotion |
| POST | `/approvals/{id}/reject` | Reject promotion |
| GET | `/audit/events` | Filterable audit log |

### Data Plane

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/cases` | Create case |
| POST | `/cases/{id}/run` | Score case |
| GET | `/runs/{id}/trace` | Run trace viewer |
| POST | `/labels/ingest` | Ingest delayed labels |
| GET | `/monitoring/alerts` | List alerts |
| GET | `/monitoring/drift` | Drift reports |
| POST | `/monitoring/check` | Run monitoring check |
| POST | `/monitoring/contracts` | Create model contract |
| GET | `/monitoring/baselines` | Baseline statistics |
| POST | `/evidence/{id}/generate` | Generate evidence pack |
| GET | `/evidence/{id}` | View evidence pack |
| POST | `/replay/{id}` | Replay decision |

### Observability & Demo

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/metrics` | Prometheus metrics |
| GET | `/health` | Health check |
| POST | `/demo/seed` | Seed initial data |
| POST | `/demo/run-full` | Full end-to-end demo |

## Frontend Pages

| Page | Purpose |
|------|---------|
| Dashboard | System overview and quick actions |
| Models | Model registry with lifecycle management |
| Experiments | Training run history and comparison |
| Datasets | Dataset registry and generation |
| Policies | Policy editor for governance gates |
| Monitors | Monitor configuration and rules |
| Drift | Drift setup, baseline configuration, and diagnostics |
| Approvals | Maker/checker approval inbox |
| Cases | Case intake and scoring form |
| Dashboards | Monitoring dashboards with drift metrics |
| Alerts | Alert and incident management |
| Evidence | Evidence pack viewer |
| Audit | Immutable audit log viewer |
| Runs | Per-run trace and artifact viewer |

## Environment Variables

All configuration is in a single `.env` file at the repo root:

| Variable | Description | Default |
|----------|-------------|---------|
| `FRONTEND_PORT` | Next.js dev server port | `3024` |
| `BACKEND_PORT` | FastAPI server port | `8024` |
| `DATA_DIR` | Persistent data directory | `/data` |
| `SEED` | Random seed for reproducibility | `42` |
| `DRIFT_MODE` | Drift simulation mode | `none` |
| `CORS_ORIGINS` | Allowed CORS origins | `http://localhost:3024` |
| `PROMETHEUS_ENABLED` | Enable Prometheus metrics | `true` |

## Project Structure

```
AuditMesh/
├── backend/
│   └── app/
│       ├── main.py              # FastAPI app with lifespan
│       ├── config.py            # Pydantic settings
│       ├── models/schemas.py    # 25+ Pydantic data classes
│       ├── storage/             # Atomic JSON/JSONL/CSV operations
│       ├── services/            # 26 service modules
│       └── routes/              # 14 route modules
├── frontend/
│   └── src/
│       ├── app/                 # 14 Next.js pages
│       ├── lib/api.ts           # Typed API client
│       └── styles/globals.css   # Tailwind + custom styles
├── infra/
│   ├── prometheus/              # Metrics scraping config
│   └── grafana/                 # Datasource provisioning
├── scripts/demo.sh              # Lifecycle curl walkthrough
├── Documentation/               # Specs, plans, and process flows
├── docker-compose.yml           # 4 services: backend, frontend, prometheus, grafana
└── .env                         # Shared configuration
```
