# AuditMesh Page-Wise Implications

This document explains what each UI page implies about system state and behavior.

## Dashboard (Home)
- Implies overall system health and control-plane posture.
- Summarizes counts for models, active deployments, approvals, and alerts.
- “Run Full Demo” implies a full lifecycle execution (generate → train → gate → approve → deploy → score → monitor → evidence).

## Model Registry
- Implies which model versions exist and their lifecycle stage.
- Shows eligibility for promotion and activation.
- “Promote to Staging/Prod” implies gate evaluation + approval creation.
- “Activate” implies the model becomes the live champion deployment.

## Experiments
- Implies training runs are tracked and comparable.
- Selecting a run implies access to metrics, SHAP summaries, and model signature.

## Datasets
- Implies datasets are versioned and registered with metadata.
- Shows lineage by listing models trained from each dataset.
- “Generate Dataset” implies synthetic data creation and registry entry.

## Policies
- Implies global policy-as-code governance rules are active.
- Severity here controls enforcement (blocking vs non-blocking).
- Policies govern promotion gates and runtime gating decisions.

## Monitors
- Implies active monitoring rules and thresholds for alerting.
- Severity here controls alert/incident priority (warning vs critical), not blocking.

## Approvals
- Implies maker/checker workflow is required for promotion.
- “Failed Gates” indicates which governance checks blocked the promotion.
- Approve/Reject implies model lifecycle transitions and audit events.

## Audit Viewer
- Implies append-only, immutable event trail exists for governance actions.
- Shows who did what, when, and on which resource.

## Case Intake
- Implies a live scoring entry point exists (data plane).
- Requires an active deployment; otherwise scoring is blocked.
- Produces a run with trace, monitoring snapshot, and prediction artifacts.

## Monitoring Dashboards
- Implies runtime telemetry is being collected (SLIs/SLOs, drift, performance).
- “Run Monitoring Check” implies drift and alert evaluation over recent runs.
- SLO breach indicates operational targets are not being met.

## Alerts
- Implies active alerts and incidents are generated from monitoring rules.
- Severity reflects operational priority, not governance enforcement.

## Evidence Packs
- Implies regulator-ready evidence can be generated for a run.
- Shows integrity hash, prediction, model info, approvals, and audit trail.
- “Replay Decision” implies reproducibility with pinned inputs and model.
