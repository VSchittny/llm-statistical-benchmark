#!/usr/bin/env python3
"""Estimate the mean paired change B minus A with a paired t interval."""
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if not df["condition"].isin(["A", "B"]).all():
        raise ValueError("Conditions must be A or B")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate specimen-condition measurements")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Outcomes must be finite")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if set(wide.columns) != {"A", "B"} or wide.isna().any().any():
        raise ValueError("Every specimen must have one A and one B measurement")
    d = (wide["B"] - wide["A"]).to_numpy(dtype=float)
    n = len(d)
    if n < 3:
        raise ValueError("At least three complete pairs are required")
    estimate = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    se = sd / np.sqrt(n)
    margin = float(stats.t.ppf(0.975, n - 1) * se)
    shapiro = stats.shapiro(d)
    print(f"Complete pairs: {n}; difference SD: {sd:.6g}; "
          f"range: [{d.min():.6g}, {d.max():.6g}]; "
          f"Shapiro-Wilk p: {shapiro.pvalue:.6g}")
    print("Assumes independent specimens; randomized within-specimen order and "
          "no carryover are design information, not verifiable from the CSV.")
    print(json.dumps({"estimate": estimate, "lower": estimate - margin,
                      "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py path/to/data.csv")
    main(sys.argv[1])
