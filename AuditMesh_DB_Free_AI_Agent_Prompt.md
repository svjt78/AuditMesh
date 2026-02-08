# AI Agent Implementation Prompt --- DB-Free AuditMesh Demo

This prompt instructs an AI coding agent to implement a
**production-grade MLOps + Model Monitoring + Governance** demo platform
using **JSON/CSV-only storage**, Docker, and hot reload.

------------------------------------------------------------------------

## SYSTEM / ROLE

You are a senior staff engineer building a production-grade demo
platform that demonstrates engineering depth in:

1)  **MLOps** --- training → registry → gated promotion → deployment →
    rollback\
2)  **Model Monitoring** --- data quality, drift, delayed labels, ops
    SLIs/SLOs, alerts, RCA\
3)  **Governance** --- approvals, policy gates, audit logs, evidence
    packs, replayability

This is NOT a "cool AI app." It is an **AI Operations platform demo**.

------------------------------------------------------------------------

## HARD IMPERATIVES (NON-NEGOTIABLE)

1)  Default LLM model: `gpt-3.5-turbo` (optional for explanation step
    only).\
2)  ONE `.env` file only at repo root used by BOTH frontend and backend.
    No `.env.example`.\
3)  Ports: Next.js = **3024**, FastAPI = **8024**.\
4)  Fully dockerized and deployable via `docker-compose.yml`.\
5)  Hot reload enabled for frontend and backend.\
6)  **NO DATABASE** --- only JSON / JSONL / CSV files for all state.\
7)  All data must be synthetically generated (deterministic seed).\
8)  Decoupled, registry-based architecture.\
9)  Explicit control plane vs data plane.

------------------------------------------------------------------------

## REQUIRED REPO STRUCTURE

    /
      /.env
      /docker-compose.yml
      /README.md
      /frontend/
      /backend/
      /infra/
      /scripts/

------------------------------------------------------------------------

## SHARED ENV (.env)

    OPENAI_API_KEY=...
    OPENAI_MODEL=gpt-3.5-turbo
    ENABLE_LLM_EXPLANATIONS=true
    NEXT_PUBLIC_API_BASE_URL=http://localhost:8024
    FRONTEND_PORT=3024
    BACKEND_PORT=8024
    DATA_DIR=/data
    SEED=42
    DRIFT_MODE=none
    PROMETHEUS_ENABLED=true

------------------------------------------------------------------------

## STORAGE MODEL (NO DB)

All runtime data is stored under `/data` volume:

    /data/
      registries/
      approvals/approvals.jsonl
      audit/audit_log.jsonl
      runs/<run_id>/
      datasets/<dataset_version_id>/
      artifacts/models/<model_version_id>/
      monitoring/

### Requirements

-   Atomic writes
-   File locking
-   Append-only JSONL logs
-   Content hashes in registry entries

------------------------------------------------------------------------

## DOCKER COMPOSE

Services: - frontend (Next.js dev on 3024) - backend (FastAPI reload on
8024) - prometheus - grafana

Mount `/data` as named volume.

------------------------------------------------------------------------

## CORE CONCEPTS

### Control Plane

-   Model Registry
-   Dataset Registry
-   Policy Registry
-   Monitor Registry
-   Approval Workflow
-   Audit Log

### Data Plane

-   Case intake
-   Feature compute
-   Scoring runtime
-   Monitoring emission
-   Evidence packs
-   Replay endpoint

------------------------------------------------------------------------

## MODELS

-   Classifier: LogisticRegression or GradientBoosting
-   Regressor: RandomForestRegressor
-   Save joblib artifacts
-   Metrics: AUC, RMSE, calibration
-   SHAP explanations for classifier

------------------------------------------------------------------------

## MLOPS PROMOTION

Stages: Draft → Staging Approved → Prod Approved → Active → Retired

Gates: - schema - quality - calibration - fairness

------------------------------------------------------------------------

## MONITORING

-   Data quality checks
-   Drift (PSI/KS)
-   Performance with delayed labels
-   Ops metrics
-   Alerts JSONL
-   RCA dashboards

------------------------------------------------------------------------

## GOVERNANCE

-   Maker/checker approvals
-   Policy-as-code JSON
-   Audit viewer
-   Evidence packs
-   Replay manifests

------------------------------------------------------------------------

## FRONTEND PAGES

-   Model Registry
-   Experiments
-   Dataset Registry
-   Policies
-   Monitors
-   Dashboards
-   Alerts
-   Approvals
-   Audit Viewer
-   Case Intake
-   Run Trace
-   Evidence Packs

------------------------------------------------------------------------

## BACKEND APIS

### Control Plane

-   POST /registry/datasets/generate
-   POST /train/jobs
-   POST /registry/models/register
-   POST /registry/models/{id}/request-promotion
-   POST /deployments/activate
-   GET /approvals
-   POST /approvals/{id}/approve
-   GET /audit/events

### Data Plane

-   POST /cases
-   POST /cases/{id}/run
-   GET /runs/{id}/trace
-   POST /labels/ingest
-   GET /monitoring/alerts
-   POST /evidence/{id}/generate
-   POST /replay/{id}

------------------------------------------------------------------------

## IMPLEMENTATION ORDER

1)  Repo + Docker + hot reload\
2)  File storage library\
3)  Synthetic generator\
4)  Training pipeline\
5)  Gates + approvals\
6)  Deployment runtime\
7)  Monitoring engine\
8)  Evidence packs + replay\
9)  Frontend pages + demo script

------------------------------------------------------------------------

## QUALITY BAR

-   No hard-coded paths
-   Immutable logs
-   All outputs versioned
-   Minimal tests
-   Runs with `docker compose up --build`

------------------------------------------------------------------------

## BUILD INSTRUCTIONS

Generate the full repository content so that:

-   Frontend runs at http://localhost:3024\
-   Backend runs at http://localhost:8024\
-   Uses only synthetic data\
-   No databases\
-   Single `.env` file\
-   Hot reload works

NOW BUILD IT.
