#!/usr/bin/env python3
"""Estimate the mean paired difference B minus A with a Student t interval."""
import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("Required columns: unit, condition, outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be A and B")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"].to_numpy()).all():
        raise ValueError("Outcomes must be finite")
    if data.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate unit-condition measurement")
    pairs = data.pivot(index="unit", columns="condition", values="outcome")
    if pairs[["A", "B"]].isna().any().any():
        raise ValueError("Incomplete specimen pairs")
    d = (pairs["B"] - pairs["A"]).to_numpy()
    n = len(d)
    if n < 3:
        raise ValueError("At least three pairs required")
    mean = float(np.mean(d))
    se = float(stats.sem(d))
    critical = float(stats.t.ppf(0.975, n - 1))
    shapiro = stats.shapiro(d)
    q1, q3 = np.quantile(d, [0.25, 0.75])
    iqr = q3 - q1
    outliers = int(((d < q1 - 1.5 * iqr) | (d > q3 + 1.5 * iqr)).sum())
    print(f"Complete pairs: {n}; difference SD: {np.std(d, ddof=1):.6g}; "
          f"Shapiro-Wilk p: {shapiro.pvalue:.6g}; 1.5-IQR outliers: {outliers}")
    print("Assumes independent specimens; randomized order and no carryover are design statements.")
    print(json.dumps({"estimate": mean, "lower": mean - critical * se,
                      "upper": mean + critical * se}, allow_nan=False))

if __name__ == "__main__":
    main(sys.argv[1])
