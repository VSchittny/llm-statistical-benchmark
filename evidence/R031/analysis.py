#!/usr/bin/env python3
"""Estimate the mean paired B-minus-A difference and its t confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if not data["condition"].isin(["A", "B"]).all():
        raise ValueError("Conditions must be A or B")
    if data.duplicated(["unit", "condition"]).any():
        raise ValueError("Repeated measurement for a unit and condition")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcome must be finite")
    pairs = data.pivot(index="unit", columns="condition", values="outcome")
    if not {"A", "B"}.issubset(pairs.columns) or pairs[["A", "B"]].isna().any().any():
        raise ValueError("Every specimen must have both A and B")
    d = (pairs["B"] - pairs["A"]).to_numpy()
    n = len(d)
    if n < 2:
        raise ValueError("At least two complete specimens are required")
    estimate = float(np.mean(d))
    se = float(np.std(d, ddof=1) / np.sqrt(n))
    critical = stats.t.ppf(0.975, n - 1)
    q1, q3 = np.quantile(d, [0.25, 0.75])
    iqr = q3 - q1
    outliers = int(np.sum((d < q1 - 1.5 * iqr) | (d > q3 + 1.5 * iqr)))
    print(f"Complete pairs: {n}; IQR outliers: {outliers}", file=sys.stderr)
    if 3 <= n <= 5000 and np.ptp(d) > 0:
        print(f"Shapiro-Wilk p: {stats.shapiro(d).pvalue:.6g}", file=sys.stderr)
    print(json.dumps({"estimate": estimate, "lower": float(estimate - critical * se),
                      "upper": float(estimate + critical * se)}))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py CSV_PATH")
    main(sys.argv[1])
