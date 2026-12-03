#!/usr/bin/env python3
"""Paired mean B-A and two-sided 95% Student t confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(df.columns) or df[required].isna().any().any():
        raise ValueError("Required fields must be present and nonmissing")
    if set(df["condition"]) != {"A", "B"} or df.duplicated(["unit", "condition"]).any():
        raise ValueError("Each specimen must have exactly one A and one B")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Outcomes must be finite")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide.isna().any().any():
        raise ValueError("Incomplete specimen pair")
    diff = (wide["B"] - wide["A"]).to_numpy()
    n = len(diff)
    if n < 2:
        raise ValueError("At least two independent specimens are required")
    mean = float(np.mean(diff))
    se = float(np.std(diff, ddof=1) / np.sqrt(n))
    margin = float(stats.t.ppf(0.975, n - 1) * se)
    q1, q3 = np.quantile(diff, [0.25, 0.75])
    outliers = int(np.sum((diff < q1 - 1.5 * (q3-q1)) | (diff > q3 + 1.5 * (q3-q1))))
    if 3 <= n <= 5000:
        p_normal = float(stats.shapiro(diff).pvalue)
        print(f"n={n}; Shapiro-Wilk p={p_normal:.6g}; IQR outliers={outliers}", file=sys.stderr)
    print(json.dumps({"estimate": mean, "lower": mean-margin, "upper": mean+margin}, allow_nan=False))

if __name__ == "__main__":
    main(sys.argv[1])
