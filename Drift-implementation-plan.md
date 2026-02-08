Drift Monitoring Process Flow Implementation Plan
Context
The AuditMesh platform already has basic drift detection (PSI/KS for numeric features only), but the Drift_Monitoring_Process_Flow_Production.md spec calls for a production-grade, end-to-end flow covering 8 phases and 25 steps. This plan fills the gaps: baseline management, categorical drift, prediction drift, rolling windows, diagnostics, retraining triggers, audit integration, and frontend enhancements.

Gap Analysis Summary
Process Flow Step	Status	Gap
Phase 0: Model contract & baseline	Missing	No formal contract or persisted baseline statistics
Phase 1: Runtime event capture	Partial	Monitoring snapshot exists but missing raw categorical values
Phase 2: Rolling windows	Missing	Currently loads ALL runs; no time/count windowing
Phase 3: Numeric drift (PSI/KS)	Done	Exists in drift_detector.py
Phase 3: Categorical drift	Missing	Only numeric features supported
Phase 4: Prediction & confidence drift	Missing	No output distribution drift
Phase 5: Severity classification	Partial	Uses none/moderate/severe instead of normal/warning/critical; no composite score
Phase 6: Prometheus + runtime gates	Done	Already exists
Phase 6: Retraining trigger	Missing	No persistent-drift detection
Phase 7: Diagnostics	Missing	No feature ranking, DQ/perf correlation
Phase 8: Drift snapshots	Done	Reports saved as JSON
Phase 8: Audit events for drift	Missing	Drift events not logged to audit trail
Phase 8: Drift in evidence packs	Partial	Only basic monitoring_snapshot; no full drift state
Implementation Steps
Step 1: Pydantic Schemas
File: backend/app/models/schemas.py

Add FeatureContract, ModelContract, BaselineStatistics, WindowConfig, RetrainingRecommendation models
Update DriftReport with new fields: categorical_scores, prediction_drift, confidence_drift, composite_drift_score, window_config, diagnostics
Step 2: Drift Detector Enhancements
File: backend/app/services/drift_detector.py

Add compute_categorical_drift(reference_freq, current_freq) — PSI over category bins + chi-square test via scipy.stats.chisquare, plus new/missing category detection
Add compute_prediction_drift(reference_preds, current_preds) — PSI + KS on prediction outputs
Add compute_confidence_drift(reference_conf, current_conf) — PSI + KS on confidence scores
Add compute_composite_drift_score(numeric_psis, categorical_psis, prediction_psi) — weighted average (0.4 numeric, 0.3 categorical, 0.3 prediction)
Update classify_drift_severity() labels: "normal" / "warning" / "critical" (was none/moderate/severe)
Update compute_drift_report() — add optional params for categorical features, prediction arrays, confidence arrays; compute all new scores; include diagnostics-ready data in report
Step 3: Baseline Service (New File)
File: backend/app/services/baseline_service.py (NEW)

create_model_contract(model_version_id, drift_policies) — builds contract from signature.json + schema.json, persists to registries/model_contracts.json
get_model_contract(contract_id), get_contracts() — registry lookups
compute_baseline_statistics(contract_id) — loads training data (or prod window), computes per-feature histograms/quantiles/frequencies, persists to monitoring/baselines/{baseline_id}.json, logs audit event
get_active_baseline(model_version_id) — returns latest baseline for model
Reuses: json_storage, csv_storage, hashing, audit_service.log_event()

Step 4: Inference Event Enhancement
File: backend/app/services/inference_service.py

Add raw_categorical_features dict to monitoring snapshot (preserves original string values before label encoding, needed for categorical drift)
Import CATEGORICAL_COLS from training_service.py
Step 5: Rolling Windows & Monitoring Orchestration
File: backend/app/services/monitoring_service.py

Add _get_feature_lists(model_version_id) — derives numeric/categorical lists from contract or signature (fallback: hardcoded NUMERIC_FEATURES)
Add _load_current_data_windowed(window_type, window_size, feature_lists) — loads monitoring snapshots with time/count windowing, collects raw categorical values + prediction/confidence arrays
Add _load_reference_categorical_data(dataset_version_id, categorical_features) — frequency tables from training CSV
Add _load_reference_predictions(dataset_version_id) — prediction distribution from eval set predictions stored at training time
Update run_monitoring_checks() to use dynamic feature lists, call enhanced compute_drift_report() with categorical + prediction drift, and invoke diagnostics + audit
Add run_monitoring_checks_windowed(window_type, window_size) — public function accepting explicit window config
Step 6: New Monitors & Retraining Trigger
File: backend/app/services/alert_service.py

Add 4 new default monitors: prediction drift (critical + warning), confidence drift, composite drift score
Add check_retraining_trigger(model_version_id, severity, consecutive_threshold=3) — counts consecutive critical alerts, creates recommendation in monitoring/retraining_tracker.jsonl
Add get_retraining_recommendations(model_version_id, status) — query recommendations
Step 7: Diagnostics
File: backend/app/services/monitoring_service.py

Add compute_drift_diagnostics(drift_report, data_quality, performance_reports):
Top 5 drifting features (sorted by PSI across numeric + categorical)
Drift-DQ correlation (check if top drifting features also have high missing/invalid rates)
Performance correlation (compare drift timeline with AUC degradation)
Root cause hints ("data pipeline issue" vs "population shift")
Attach diagnostics to drift report in run_monitoring_checks()
Step 8: Audit Events for Drift
File: backend/app/services/monitoring_service.py

After drift report computed: log_event(action="drift.computed", ...)
On severity change from previous report: log_event(action="drift.severity_changed", ...)
On retraining recommendation: log_event(action="drift.retraining_recommended", ...)
Step 9: Evidence Pack Enhancement
File: backend/app/services/evidence_service.py

Add "drift_state" to default evidence template sections
In generate_evidence_pack(), add drift_state section with latest drift report summary (severity, composite score, prediction drift, diagnostics, drifted features)
Include pending retraining recommendations if any
Step 10: Prometheus Metrics
File: backend/app/services/prometheus_metrics.py

Add gauges: auditmesh_drift_composite_score, auditmesh_prediction_drift_psi, auditmesh_categorical_drift_psi, auditmesh_retraining_recommendations_pending
Update monitoring_service.py to set these after drift computation
Step 11: App Startup
File: backend/app/main.py

Add monitoring/baselines to startup directory list
Seed new monitors via updated seed_monitors() (handles backfill of new monitors to existing registry)
Step 12: API Endpoints
File: backend/app/routes/monitoring.py

New endpoints:

POST /monitoring/contracts — create model contract
GET /monitoring/contracts — list contracts
GET /monitoring/contracts/{contract_id} — get contract
POST /monitoring/baselines/{contract_id} — compute baseline
GET /monitoring/baselines — list baselines
POST /monitoring/check/windowed — monitoring check with window config
GET /monitoring/retraining — list retraining recommendations
GET /monitoring/diagnostics/{report_id} — get diagnostics for a drift report
Step 13: Frontend API Client
File: frontend/src/lib/api.ts

Add functions: createContract, getContracts, computeBaseline, getBaselines, runWindowedCheck, getRetrainingRecommendations, getDriftDiagnostics

Step 14: Frontend Dashboard
File: frontend/src/app/dashboards/page.tsx

Enhance drift reports table with columns: Composite Score, Prediction Drift, Categorical Drift count
Update severity badge to handle both old (none/moderate/severe) and new (normal/warning/critical) labels
Add "Retraining Recommendations" card section
Add expandable diagnostics row (top drifting features, root cause hints)
Add window config controls (dropdown: count/time, input: window size) for the monitoring check button
Files Modified (Summary)
File	Action
backend/app/models/schemas.py	Edit — add 5 new models, update DriftReport
backend/app/services/drift_detector.py	Edit — add 4 functions, update 2 functions
backend/app/services/baseline_service.py	New — 6 functions
backend/app/services/inference_service.py	Edit — add raw_categorical_features to snapshot
backend/app/services/monitoring_service.py	Edit — add 6 functions, update 1 function
backend/app/services/alert_service.py	Edit — add 4 monitors, add 2 functions
backend/app/services/evidence_service.py	Edit — add drift_state section
backend/app/services/prometheus_metrics.py	Edit — add 4 gauge metrics
backend/app/main.py	Edit — add baselines dir to startup
backend/app/routes/monitoring.py	Edit — add 8 new endpoints
frontend/src/lib/api.ts	Edit — add 7 API functions
frontend/src/app/dashboards/page.tsx	Edit — enhance drift UI, add retraining + diagnostics
Verification Plan
Unit test drift_detector.py — run pytest backend/tests/ to verify storage layer still works; manually test new functions with sample arrays
Docker compose up — docker-compose up --build to verify app starts cleanly
Seed demo — POST /demo/seed then POST /demo/run-full to generate test data
Create contract — POST /monitoring/contracts with a model_version_id, verify contract is persisted
Compute baseline — POST /monitoring/baselines/{contract_id}, verify baseline JSON in /data/monitoring/baselines/
Run monitoring check — POST /monitoring/check, verify drift report includes categorical_scores, prediction_drift, composite_drift_score, diagnostics
Run windowed check — POST /monitoring/check/windowed?window_type=count&window_size=50, verify windowed results
Verify audit trail — GET /audit/events?action=drift.computed, verify drift events appear
Verify alerts — GET /monitoring/alerts, verify new prediction/composite drift alerts fire
Verify evidence — POST /evidence/{run_id}/generate, verify drift_state section present
Frontend — browse /dashboards, verify new columns, retraining section, diagnostics expand