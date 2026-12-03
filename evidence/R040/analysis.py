#!/usr/bin/env python3
"""Paired mean B minus A, with a two-sided Student t confidence interval.

Specimens are experimental units; each receives both conditions in randomized
order. Measurements within specimens are dependent. Assumes specimens are
independent and differences are approximately normal for the small-sample
t interval; randomized order and no carryover are design assumptions.
"""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("Required columns: unit, condition, outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing required values")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Nonfinite outcomes")
    if data.duplicated(["unit", "condition"]).any():
        raise ValueError("Repeated unit-condition measurements")
    paired = data.pivot(index="unit", columns="condition", values="outcome")
    if paired.isna().any().any():
        raise ValueError("Incomplete specimen pairs")
    diff = (paired["B"] - paired["A"]).to_numpy(dtype=float)
    n = len(diff)
    if n < 2:
        raise ValueError("At least two pairs are required")
    estimate = float(np.mean(diff))
    sd = float(np.std(diff, ddof=1))
    critical = float(stats.t.ppf(0.975, n-1))
    margin = critical * sd / np.sqrt(n)
    q1, q3 = np.quantile(diff, [0.25, 0.75])
    iqr = q3-q1
    outliers = int(np.sum((diff < q1-1.5*iqr) | (diff > q3+1.5*iqr)))
    if 3 <= n <= 5000 and sd > 0:
        normality = f"Shapiro-Wilk p={stats.shapiro(diff).pvalue:.6g}"
    else:
        normality = "Shapiro-Wilk unavailable"
    print(f"n={n}; SD of paired differences={sd:.6g}; "
          f"1.5-IQR outliers={outliers}; {normality}. "
          "Independence across specimens cannot be verified from these data.",
          file=sys.stderr)
    print(json.dumps({"estimate": estimate, "lower": float(estimate-margin),
                      "upper": float(estimate+margin)}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py DATA.csv")
    main(sys.argv[1])
