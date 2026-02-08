# AuditMesh AI --- MLOps, Model Monitoring & Governance Demo Platform (DB-Free Edition)

> Updated to replace database and object-store dependencies with **JSON
> / JSONL / CSV filesystem-based storage** while preserving
> production-grade controls, governance, and observability.

------------------------------------------------------------------------

## Objective

Demonstrate **production-grade engineering** in:

-   **MLOps**
-   **Model Monitoring & Observability**
-   **Governance & Auditability**

This platform prioritizes **operational rigor over model novelty**.

------------------------------------------------------------------------

## Architecture Principles

-   Control Plane vs Data Plane separation
-   Registry-driven lifecycle
-   Policy-as-code gates
-   Event-driven orchestration
-   Immutable audit logs (append-only JSONL)
-   Replayable decisions
-   Atomic file operations + file locking

------------------------------------------------------------------------

## Core Capabilities

### MLOps

-   Reproducible training pipelines (dataset hash + code hash + config)
-   Experiment tracking
-   Model registry with gated promotion
-   Champion/Challenger deployment
-   Canary releases and rollback
-   CI/CD for ML
-   Training/serving parity through shared feature code

### Monitoring

-   Data quality checks
-   Drift detection (PSI/KS)
-   Performance with delayed labels
-   Ops SLIs/SLOs
-   Alerting and incident workflows
-   Root cause analysis dashboards

### Governance

-   Inventory and lineage
-   Approval workflows (maker/checker)
-   Runtime policy gates
-   Audit logs (append-only)
-   Evidence packs (PDF + JSON)
-   Human-in-the-loop
-   Replay manifests

------------------------------------------------------------------------

## Storage Architecture (NO DATABASE)

All system state is persisted to disk using **JSON / JSONL / CSV** under
a mounted data volume.

### Directory Layout

    /data/
      registries/
        models.json
        datasets.json
        monitors.json
        policies.json
        evidence_templates.json
      approvals/
        approvals.jsonl
      audit/
        audit_log.jsonl
      runs/
        <run_id>/
          trace.jsonl
          inputs.json
          features.csv
          predictions.json
          shap_summary.json
          monitoring_snapshot.json
          evidence_pack.json
          evidence_pack.pdf
          replay_manifest.json
      datasets/
        <dataset_version_id>/
          train.csv
          eval.csv
          schema.json
          dataset_card.json
      artifacts/
        models/
          <model_version_id>/
            model.joblib
            metrics.json
            fairness.json
            calibration.json
            signature.json
      monitoring/
        drift/
        performance/
        alerts.jsonl
        incidents.jsonl

### File Discipline Requirements

-   Atomic writes (`*.tmp` then rename)
-   Cross-process file locks
-   Append-only logs for audit/approvals/traces
-   SHA-256 hashes stored for integrity
-   Immutability once artifacts are activated

------------------------------------------------------------------------

## Registries

-   Model Registry
-   Dataset & Feature Registry
-   Monitor Registry
-   Policy Registry
-   Evidence Template Registry

All registries support:

-   Versioning
-   Environment scoping (dev/staging/prod)
-   Approval states
-   Audit logging
-   Content hashes

------------------------------------------------------------------------

## Services (Logical)

-   Registry Service
-   Training Service
-   Inference Service
-   Monitoring Service
-   Governance Service
-   Evidence Pack Service
-   Orchestration Service
-   UI Console

> Services may be implemented as FastAPI modules but must preserve
> control-plane vs data-plane boundaries.

------------------------------------------------------------------------

## Key Workflows

1.  Train model on synthetic dataset
2.  Register model version
3.  Run automated gates
4.  Submit approval request
5.  Promote to prod
6.  Deploy champion/challenger
7.  Monitor in production
8.  Trigger alerts
9.  Route to review
10. Generate evidence pack
11. Replay decision

------------------------------------------------------------------------

## UI Pages

### Control Plane

-   Model Registry
-   Experiment Tracker
-   Dataset Lineage
-   Policy Console
-   Monitor Registry
-   Approvals Inbox
-   Audit Viewer

### Data Plane

-   Case Intake & Runs
-   Monitoring Dashboards
-   Alerts & Incidents
-   Run Trace Viewer
-   Evidence Packs

------------------------------------------------------------------------

## Demo Scenarios

-   Canary deployment
-   Drift injection
-   Performance degradation
-   Governance audit
-   Replayability walkthrough

------------------------------------------------------------------------

## Deployment

### Runtime

-   Docker Compose for demo
-   Kubernetes-ready manifests
-   Prometheus / Grafana
-   Mounted `/data` volume

### Services in Compose

-   frontend (Next.js)
-   backend (FastAPI)
-   prometheus
-   grafana

------------------------------------------------------------------------

## Synthetic Data Generation

All training and runtime data must be generated via seeded generators:

-   Baseline training dataset
-   Evaluation dataset
-   Streaming inference cases
-   Delayed labels
-   Seasonal and shock drift modes

------------------------------------------------------------------------

## Governance Controls

### Promotion Gates

-   Data schema validation
-   Minimum quality thresholds
-   Calibration bounds
-   Fairness deltas
-   Documentation completeness

### Runtime Gates

-   Drift severity thresholds
-   Performance degradation
-   LLM uncertainty (if enabled)
-   Ops health

------------------------------------------------------------------------

## Evidence Pack Contents

-   Input snapshot
-   Feature summary
-   Model versions
-   Predictions
-   SHAP explanation
-   Policy decisions
-   Monitoring snapshot
-   Approval records
-   Integrity hashes
-   Replay manifest

------------------------------------------------------------------------

## Interview Framing

"This system demonstrates governed ML operations with automated
promotion gates, continuous monitoring, filesystem-backed audit trails,
and regulator-ready evidence packs --- without relying on a database."
