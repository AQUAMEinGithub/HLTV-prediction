"""Optional per-year percentile normalization for HLTV Rating."""

import os
import pandas as pd


def prepare_features(df, features):
    """Return features without changing the original dataframe or CSV."""
    mode = os.getenv("RATING_MODE", "percentile").lower()
    if mode not in {"raw", "percentile"}:
        raise ValueError("RATING_MODE must be 'raw' or 'percentile'")

    x = df[features].copy()
    if mode == "percentile" and "rating" in x.columns:
        if "year" not in df.columns:
            raise ValueError("Year-wise normalization requires a 'year' column")
        x["rating"] = pd.to_numeric(x["rating"], errors="coerce").groupby(df["year"]).rank(pct=True)
    return x
