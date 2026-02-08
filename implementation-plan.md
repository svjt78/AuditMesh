AuditMesh — Implementation Plan
Context
Build a production-grade MLOps + Model Monitoring + Governance demo platform from scratch. The project currently contains only two spec documents — no code exists yet. The platform uses JSON/JSONL/CSV file-based storage (no database), is fully Dockerized with hot reload, and demonstrates operational rigor over model novelty. Proven patterns from sibling projects (DataForge, AgentMesh) will be reused.

Tech Stack: FastAPI (Python) backend on port 8024, Next.js (TypeScript) frontend on port 3024, Prometheus + Grafana, Docker Compose.

Phase 1: Repository Scaffold + Docker + Hot Reload (~18 files)
Goal: docker compose up --build serves FastAPI on :8024 and Next.js on :3024 with hot reload. Prometheus/Grafana reachable.

Files:

/.env — Single shared env file (ports, DATA_DIR, SEED, DRIFT_MODE, etc.)
/docker-compose.yml — 4 services: backend, frontend, prometheus, grafana
/.gitignore, /README.md
/backend/Dockerfile — python:3.11-slim, uvicorn --reload on 8024
/backend/requirements.txt — fastapi, uvicorn, pydantic, pydantic-settings, scikit-learn, shap, joblib, pandas, numpy, prometheus-client
/backend/app/__init__.py, /backend/app/config.py (Pydantic BaseSettings), /backend/app/main.py (FastAPI + lifespan + CORS + /health)
/frontend/Dockerfile — node:20-alpine, next dev -p 3024
/frontend/package.json — next@14, react@18, tailwindcss, recharts, @heroicons/react
/frontend/tsconfig.json, /frontend/tailwind.config.ts, /frontend/postcss.config.js
/frontend/src/app/layout.tsx (root layout + sidebar nav), /frontend/src/app/page.tsx (landing page), /frontend/src/styles/globals.css
/infra/prometheus/prometheus.yml, /infra/grafana/provisioning/datasources/prometheus.yml
Reuse: DataForge's docker-compose.yml, main.py, config.py

Verify: docker compose up --build → hit localhost:8024/health, localhost:3024, localhost:9090

Phase 2: File Storage Library (~5 files)
Goal: Reusable storage layer — JSON CRUD, append-only JSONL, CSV read/write, atomic writes (tempfile+rename), thread locks, SHA-256 hashing.

Files:

/backend/app/storage/__init__.py
/backend/app/storage/json_storage.py — load_json, save_json, find_by_id, create_item, update_item, delete_item (all use threading.Lock + tempfile.mkstemp + os.replace)
/backend/app/storage/jsonl_storage.py — append_event() (file lock + append mode), read_events(), tail_events()
/backend/app/storage/csv_storage.py — pandas-based CSV read/write with atomic write
/backend/app/storage/hashing.py — hash_file(), hash_dict() using SHA-256
Reuse: DataForge's json_storage.py — adapt and extend with JSONL/CSV support

Verify: Unit tests for all storage operations

Phase 3: Synthetic Data Generator (~6 files)
Goal: Deterministic, seeded generator for classification (fraud detection, ~15 features, 10% positive rate) and regression (loss amount) datasets. Creates train.csv, eval.csv, schema.json, dataset_card.json.

Files:

/backend/app/services/__init__.py
/backend/app/services/synthetic_generator.py — create_classification_dataset(), create_regression_dataset(), create_inference_cases(), create_delayed_labels()
/backend/app/services/dataset_service.py — orchestrates generation, writes to /data/datasets/, registers in datasets.json
/backend/app/routes/__init__.py
/backend/app/routes/registry.py — POST /registry/datasets/generate
/backend/app/models/__init__.py, /backend/app/models/schemas.py — Pydantic models
Features: claim_amount, policy_tenure_days, prior_claims_count, claimant_age, time_to_report_days, injury_count, witness_count, police_report_filed, loss_type, state, policy_type, has_attorney, employment_status, annual_income, credit_score_band

Verify: POST /registry/datasets/generate → files appear under /data/datasets/<version_id>/

Phase 4: Training Pipeline (~7 files)
Goal: Train GradientBoostingClassifier + RandomForestRegressor, compute metrics (AUC, RMSE, calibration, fairness), SHAP explanations, save joblib artifacts, register model versions.

Files:

/backend/app/services/training_service.py — trains model, computes metrics, saves artifacts
/backend/app/services/metrics_service.py — compute_classification_metrics(), compute_calibration(), compute_fairness()
/backend/app/services/shap_service.py — SHAP TreeExplainer, top-10 features
/backend/app/services/model_registry.py — register_model(), get_models(), update_model_status()
/backend/app/routes/training.py — POST /train/jobs
/backend/app/routes/models.py — GET /registry/models, GET /registry/models/{id}
/backend/app/models/training_schemas.py
Artifacts per model: model.joblib, metrics.json, fairness.json, calibration.json, signature.json (with SHA-256 hashes)

Verify: POST /train/jobs → artifacts under /data/artifacts/models/<version_id>/, entry in models.json with status "draft"

Phase 5: Promotion Gates + Approvals + Audit (~10 files)
Goal: Policy-as-code gates (schema, quality, calibration, fairness, documentation), maker/checker approval workflow, append-only audit log.

Files:

/backend/app/services/gate_engine.py — runs all promotion gates against model metrics
/backend/app/services/policy_engine.py — loads policies.json, evaluates conditions
/backend/app/services/approval_service.py — create/approve/reject approvals (JSONL)
/backend/app/services/audit_service.py — log_event() → append to audit_log.jsonl with content hash
/backend/app/routes/approvals.py — GET /approvals, POST /approvals/{id}/approve
/backend/app/routes/audit.py — GET /audit/events (filterable)
/backend/app/routes/policies.py — GET /registry/policies, PUT /registry/policies
/backend/app/models/governance_schemas.py
Seed: /data/registries/policies.json, /data/registries/evidence_templates.json
Promotion stages: Draft → Staging Approved → Prod Approved → Active → Retired

Verify: POST /registry/models/{id}/request-promotion → gates run, approval created, audit events logged. POST /approvals/{id}/approve → status transitions.

Phase 6: Deployment Runtime / Inference (~8 files)
Goal: Case intake, feature computation, model scoring (champion/challenger), per-run trace logging.

Files:

/backend/app/services/deployment_service.py — activate model, champion/challenger routing
/backend/app/services/inference_service.py — load model, compute features, predict, SHAP, create trace
/backend/app/services/feature_service.py — transform raw input to model-ready features (training/serving parity)
/backend/app/services/trace_service.py — manages per-run trace.jsonl
/backend/app/routes/cases.py — POST /cases, POST /cases/{id}/run
/backend/app/routes/runs.py — GET /runs/{id}/trace
/backend/app/routes/deployments.py — POST /deployments/activate
/backend/app/models/inference_schemas.py
Per-run artifacts: trace.jsonl, inputs.json, features.csv, predictions.json, shap_summary.json, monitoring_snapshot.json

Verify: Create case → run it → verify all artifacts under /data/runs/<run_id>/

Phase 7: Monitoring Engine (~10 files)
Goal: Data quality, drift detection (PSI/KS), performance tracking with delayed labels, ops SLIs/SLOs, alerting, Prometheus metrics.

Files:

/backend/app/services/monitoring_service.py — orchestrates all checks
/backend/app/services/drift_detector.py — PSI (<0.1 ok, 0.1-0.25 moderate, >0.25 severe), KS test
/backend/app/services/performance_tracker.py — joins predictions with delayed labels, computes metrics over time windows
/backend/app/services/alert_service.py — evaluate rules, create alerts/incidents (JSONL)
/backend/app/services/sli_service.py — latency p50/p95/p99, error rate, throughput
/backend/app/routes/monitoring.py — GET /monitoring/alerts, GET /monitoring/drift, GET /monitoring/performance
/backend/app/routes/labels.py — POST /labels/ingest
/backend/app/models/monitoring_schemas.py
/backend/app/services/prometheus_metrics.py — counters/gauges for predictions, latency, drift, alerts
Seed: /data/registries/monitors.json
DRIFT_MODE env: none/seasonal/shock for demo drift injection

Verify: Ingest labels → drift reports generated → alerts in alerts.jsonl → metrics on /metrics

Phase 8: Evidence Packs + Replay (~6 files)
Goal: Generate comprehensive evidence packs (input, features, model info, predictions, SHAP, policy decisions, monitoring, approvals, integrity hashes). Replay endpoint re-executes from manifest.

Files:

/backend/app/services/evidence_service.py — collects all run artifacts into evidence_pack.json
/backend/app/services/replay_service.py — loads manifest, re-scores with pinned model+input, compares results
/backend/app/routes/evidence.py — POST /evidence/{id}/generate, GET /evidence/{id}
/backend/app/routes/replay.py — POST /replay/{id}
/backend/app/models/evidence_schemas.py
Seed: /data/registries/evidence_templates.json
Verify: Generate evidence pack → verify JSON with integrity hashes. Replay → new run with matching predictions.

Phase 9: Frontend Pages + Demo Script (~30 files)
Goal: All 12 UI pages with real data + demo orchestration script.

Shared Components
/frontend/src/components/ — AppHeader, Sidebar, StatusBadge, DataTable, MetricCard
/frontend/src/lib/api.ts — typed API client
/frontend/src/lib/types.ts — TypeScript interfaces
Control Plane Pages (7)
/frontend/src/app/models/page.tsx — Model Registry (list, status, metrics, promotion actions)
/frontend/src/app/experiments/page.tsx — Training runs comparison
/frontend/src/app/datasets/page.tsx — Dataset Registry with schema viewer
/frontend/src/app/policies/page.tsx — Policy gates editor
/frontend/src/app/monitors/page.tsx — Monitor Registry
/frontend/src/app/approvals/page.tsx — Approvals Inbox (approve/reject)
/frontend/src/app/audit/page.tsx — Audit Viewer (filterable log)
Data Plane Pages (5)
/frontend/src/app/cases/page.tsx — Case Intake form
/frontend/src/app/runs/[id]/page.tsx — Run Trace Viewer (timeline + SHAP)
/frontend/src/app/dashboards/page.tsx — Monitoring Dashboards (drift/perf charts via recharts)
/frontend/src/app/alerts/page.tsx — Alerts & Incidents
/frontend/src/app/evidence/[id]/page.tsx — Evidence Pack viewer + replay button
Demo Orchestration
/backend/app/services/demo_runner.py — ensure_seeded() (runs on startup), run_full_demo()
/backend/app/routes/demo.py — POST /demo/seed, POST /demo/run-full
/scripts/demo.sh — curl-based lifecycle walkthrough
Verify: All pages render with real data. Demo script completes full lifecycle.

Dependency Chain

Phase 1 (Scaffold) → Phase 2 (Storage) → Phase 3 (Generator) → Phase 4 (Training) → Phase 5 (Gates/Approvals) → Phase 6 (Inference) → Phase 7 (Monitoring) → Phase 8 (Evidence/Replay) → Phase 9 (Frontend/Demo)
Verification (End-to-End)
docker compose up --build starts all 4 services
POST /demo/seed generates datasets, trains models, runs gates, approves, deploys
Navigate to localhost:3024 — all 12 pages display real data
Submit a case via UI → view run trace → view SHAP explanations
Ingest delayed labels → drift/performance reports generated → alerts fire
Generate evidence pack → verify integrity → replay decision
Audit viewer shows complete immutable event trail
Prometheus metrics visible at localhost:9090, Grafana at localhost:3001