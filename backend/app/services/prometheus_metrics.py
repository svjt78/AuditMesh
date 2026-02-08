from prometheus_client import Counter, Histogram, Gauge

# Prediction metrics
predictions_total = Counter(
    "auditmesh_predictions_total",
    "Total number of predictions made",
    ["model_version"],
)

prediction_latency = Histogram(
    "auditmesh_prediction_latency_seconds",
    "Prediction latency in seconds",
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
)

# Drift metrics
drift_psi = Gauge(
    "auditmesh_drift_psi",
    "Overall drift PSI score",
    ["model_version"],
)

drift_composite_score = Gauge(
    "auditmesh_drift_composite_score",
    "Composite drift score",
    ["model_version"],
)

prediction_drift_psi = Gauge(
    "auditmesh_prediction_drift_psi",
    "Prediction drift PSI score",
    ["model_version"],
)

categorical_drift_psi = Gauge(
    "auditmesh_categorical_drift_psi",
    "Categorical drift PSI score",
    ["model_version"],
)

retraining_recommendations_pending = Gauge(
    "auditmesh_retraining_recommendations_pending",
    "Pending retraining recommendations",
    ["model_version"],
)

# Model metrics
model_auc = Gauge(
    "auditmesh_model_auc",
    "Current model AUC",
    ["model_version"],
)

# Alert metrics
active_alerts = Gauge(
    "auditmesh_active_alerts",
    "Number of active alerts",
    ["severity"],
)

# Training metrics
training_jobs_total = Counter(
    "auditmesh_training_jobs_total",
    "Total training jobs executed",
)
