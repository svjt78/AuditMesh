import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional


STATES = ["CA", "TX", "FL", "NY", "IL", "PA", "OH", "GA", "NC", "MI"]
LOSS_TYPES = ["collision", "theft", "liability", "comprehensive", "property"]
POLICY_TYPES = ["standard", "premium", "basic"]
EMPLOYMENT_STATUSES = ["employed", "self_employed", "unemployed", "retired", "student"]
CREDIT_BANDS = ["excellent", "good", "fair", "poor"]


def create_classification_dataset(
    n_samples: int = 5000,
    seed: int = 42,
    fraud_rate: float = 0.10,
    drift_mode: str = "none",
) -> pd.DataFrame:
    """Generate a synthetic insurance fraud classification dataset."""
    rng = np.random.RandomState(seed)

    data: Dict[str, Any] = {}

    # Continuous features
    data["claim_amount"] = rng.lognormal(mean=8.0, sigma=1.2, size=n_samples).clip(100, 500000)
    data["policy_tenure_days"] = rng.randint(30, 3650, size=n_samples)
    data["prior_claims_count"] = rng.poisson(lam=1.5, size=n_samples)
    data["claimant_age"] = rng.normal(loc=42, scale=14, size=n_samples).clip(18, 85).astype(int)
    data["time_to_report_days"] = rng.exponential(scale=5.0, size=n_samples).clip(0, 180).astype(int)
    data["injury_count"] = rng.poisson(lam=0.8, size=n_samples)
    data["witness_count"] = rng.poisson(lam=1.2, size=n_samples)
    data["annual_income"] = rng.lognormal(mean=10.8, sigma=0.6, size=n_samples).clip(15000, 500000)

    # Boolean features
    data["police_report_filed"] = rng.binomial(1, 0.6, size=n_samples)
    data["has_attorney"] = rng.binomial(1, 0.25, size=n_samples)

    # Categorical features
    data["loss_type"] = rng.choice(LOSS_TYPES, size=n_samples)
    data["state"] = rng.choice(STATES, size=n_samples)
    data["policy_type"] = rng.choice(POLICY_TYPES, size=n_samples)
    data["employment_status"] = rng.choice(EMPLOYMENT_STATUSES, size=n_samples)
    data["credit_score_band"] = rng.choice(CREDIT_BANDS, size=n_samples, p=[0.25, 0.35, 0.25, 0.15])

    df = pd.DataFrame(data)

    # Generate fraud labels based on feature correlations
    fraud_score = (
        0.3 * (df["claim_amount"] > df["claim_amount"].quantile(0.8)).astype(float)
        + 0.2 * (df["time_to_report_days"] > 30).astype(float)
        + 0.15 * (df["prior_claims_count"] > 3).astype(float)
        + 0.1 * (df["has_attorney"] == 1).astype(float)
        + 0.1 * (df["police_report_filed"] == 0).astype(float)
        + 0.05 * (df["witness_count"] == 0).astype(float)
        + 0.1 * (df["claimant_age"] < 25).astype(float)
    )
    # Calibrate threshold to achieve target fraud rate
    threshold = np.percentile(fraud_score, (1 - fraud_rate) * 100)
    noise = rng.normal(0, 0.05, size=n_samples)
    df["is_fraud"] = ((fraud_score + noise) >= threshold).astype(int)

    # Apply drift if requested
    if drift_mode == "seasonal":
        # Gradually shift claim_amount distribution
        shift = np.linspace(0, 0.3, n_samples)
        df["claim_amount"] = df["claim_amount"] * (1 + shift)
    elif drift_mode == "shock":
        # Abrupt shift in the last 20% of data
        shock_start = int(n_samples * 0.8)
        df.loc[shock_start:, "claim_amount"] = df.loc[shock_start:, "claim_amount"] * 2.0
        df.loc[shock_start:, "time_to_report_days"] = (
            df.loc[shock_start:, "time_to_report_days"] * 3
        ).astype(int)

    return df


def create_regression_dataset(
    n_samples: int = 5000,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a synthetic loss amount regression dataset."""
    rng = np.random.RandomState(seed + 1)

    data: Dict[str, Any] = {}

    data["claim_amount"] = rng.lognormal(mean=8.0, sigma=1.2, size=n_samples).clip(100, 500000)
    data["policy_tenure_days"] = rng.randint(30, 3650, size=n_samples)
    data["prior_claims_count"] = rng.poisson(lam=1.5, size=n_samples)
    data["claimant_age"] = rng.normal(loc=42, scale=14, size=n_samples).clip(18, 85).astype(int)
    data["time_to_report_days"] = rng.exponential(scale=5.0, size=n_samples).clip(0, 180).astype(int)
    data["injury_count"] = rng.poisson(lam=0.8, size=n_samples)
    data["witness_count"] = rng.poisson(lam=1.2, size=n_samples)
    data["annual_income"] = rng.lognormal(mean=10.8, sigma=0.6, size=n_samples).clip(15000, 500000)
    data["police_report_filed"] = rng.binomial(1, 0.6, size=n_samples)
    data["has_attorney"] = rng.binomial(1, 0.25, size=n_samples)
    data["loss_type"] = rng.choice(LOSS_TYPES, size=n_samples)
    data["state"] = rng.choice(STATES, size=n_samples)
    data["policy_type"] = rng.choice(POLICY_TYPES, size=n_samples)
    data["employment_status"] = rng.choice(EMPLOYMENT_STATUSES, size=n_samples)
    data["credit_score_band"] = rng.choice(CREDIT_BANDS, size=n_samples, p=[0.25, 0.35, 0.25, 0.15])

    df = pd.DataFrame(data)

    # Target: predicted loss amount
    base_loss = df["claim_amount"] * 0.6
    severity_factor = (1 + 0.1 * df["injury_count"] + 0.05 * df["prior_claims_count"])
    noise = rng.lognormal(mean=0, sigma=0.3, size=n_samples)
    df["predicted_loss_amount"] = (base_loss * severity_factor * noise).clip(50, 300000)

    return df


def create_inference_cases(
    n_cases: int = 100,
    seed: int = 42,
    drift_mode: str = "none",
) -> List[Dict[str, Any]]:
    """Generate synthetic inference cases for scoring."""
    df = create_classification_dataset(
        n_samples=n_cases, seed=seed + 100, drift_mode=drift_mode
    )
    # Drop the target column
    df = df.drop(columns=["is_fraud"])
    return df.to_dict(orient="records")


def create_delayed_labels(
    case_ids: List[str],
    seed: int = 42,
    fraud_rate: float = 0.10,
) -> List[Dict[str, Any]]:
    """Generate delayed ground truth labels for scored cases."""
    rng = np.random.RandomState(seed + 200)
    labels = []
    for case_id in case_ids:
        labels.append({
            "case_id": case_id,
            "actual_label": int(rng.random() < fraud_rate),
            "label_timestamp": pd.Timestamp.now().isoformat(),
        })
    return labels


def generate_schema(df: pd.DataFrame, target_column: str) -> Dict[str, Any]:
    """Generate a schema descriptor from a DataFrame."""
    columns = []
    for col in df.columns:
        col_info: Dict[str, Any] = {
            "name": col,
            "dtype": str(df[col].dtype),
            "nullable": bool(df[col].isnull().any()),
        }
        if df[col].dtype == "object":
            col_info["type"] = "categorical"
            col_info["categories"] = sorted(df[col].unique().tolist())
        elif df[col].dtype in ("int64", "int32"):
            col_info["type"] = "integer"
            col_info["min"] = int(df[col].min())
            col_info["max"] = int(df[col].max())
        else:
            col_info["type"] = "float"
            col_info["min"] = float(df[col].min())
            col_info["max"] = float(df[col].max())
        columns.append(col_info)

    return {
        "columns": columns,
        "target_column": target_column,
        "feature_columns": [c["name"] for c in columns if c["name"] != target_column],
        "n_features": len(columns) - 1,
    }
