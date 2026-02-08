import json
import os
import numpy as np
import pandas as pd
from typing import Any, Dict, List

from app.services.training_service import CATEGORICAL_COLS


def compute_features(
    raw_input: Dict[str, Any],
    label_encoders: dict,
    feature_names: List[str],
) -> pd.DataFrame:
    """Transform raw input into model-ready features (training/serving parity)."""
    df = pd.DataFrame([raw_input])

    # Encode categorical columns using the same encoders from training
    for col in CATEGORICAL_COLS:
        if col in df.columns and col in label_encoders:
            le = label_encoders[col]
            df[col] = df[col].astype(str).map(
                lambda x, _le=le: (
                    _le.transform([x])[0] if x in _le.classes_ else -1
                )
            )

    # Ensure all expected features are present
    for feat in feature_names:
        if feat not in df.columns:
            df[feat] = 0

    # Reorder columns to match training order
    df = df[feature_names]

    return df
