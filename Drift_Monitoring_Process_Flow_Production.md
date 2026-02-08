# Drift Monitoring Process Flow (Production)

This document describes a **production-grade, end-to-end process flow**
for monitoring and calculating drift in machine learning models.

------------------------------------------------------------------------

## 0. One-Time Setup (Baseline & Contracts)

1.  Define model contract (schema, ranges, missingness thresholds)
2.  Select baseline window (training or last healthy prod window)
3.  Persist baseline statistics (histograms, quantiles, frequencies)
4.  Define drift policies and thresholds

------------------------------------------------------------------------

## 1. Runtime Event Capture

5.  Inference request received
6.  Validate input features
7.  Emit prediction event (features summary, prediction, confidence,
    latency)

------------------------------------------------------------------------

## 2. Windowing & Aggregation

8.  Aggregate events into rolling windows
9.  Compute window statistics matching baseline structure

------------------------------------------------------------------------

## 3. Feature Drift Computation

10. Compute PSI / KS for numerical features
11. Compute frequency drift for categorical features

------------------------------------------------------------------------

## 4. Prediction Drift

12. Compute prediction distribution drift
13. Detect confidence distribution shifts

------------------------------------------------------------------------

## 5. Severity Classification

14. Apply thresholds (Normal / Warning / Critical)
15. Aggregate drift across features
16. Create drift alert with impacted models

------------------------------------------------------------------------

## 6. Production Actions

17. Notify monitoring systems
18. Apply runtime gates (route to review / disable automation)
19. Trigger retraining if persistent

------------------------------------------------------------------------

## 7. Diagnostics

20. Analyze top drifting features
21. Correlate with data quality issues
22. Correlate with delayed performance metrics

------------------------------------------------------------------------

## 8. Governance & Audit

23. Persist drift snapshots
24. Write audit events
25. Include drift state in evidence packs

------------------------------------------------------------------------

## PSI Formula

PSI = Σ (pᵢ − qᵢ) × ln(pᵢ / qᵢ)

------------------------------------------------------------------------

## Interview Framing

Drift is an operational risk signal, not just a statistic.
