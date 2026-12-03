#!/usr/bin/env python3
"""Estimate mean specimen-level B minus A with a paired Student t interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, outcome")
    df = df[required].copy()
    if df.isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(df["condition"].unique()) != {"A", "B"}:
        raise ValueError("Conditions must be exactly A and B")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Outcomes must be finite")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate specimen-condition measurements")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide.isna().any().any() or len(wide) < 2:
        raise ValueError("At least two complete pairs are required")
    d = (wide["B"] - wide["A"]).to_numpy(dtype=float)
    n = len(d)
    estimate = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    margin = float(stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n))
    q1, q3 = np.quantile(d, [0.25, 0.75])
    iqr = q3 - q1
    outliers = int(np.sum((d < q1 - 1.5*iqr) | (d > q3 + 1.5*iqr)))
    print(f"Complete pairs: {n}; difference SD: {sd}; 1.5-IQR flagged differences: {outliers}")
    if 3 <= n <= 5000 and sd > 0:
        print(f"Shapiro-Wilk normality test for paired differences: {stats.shapiro(d)}")
    print("Inference assumes independent specimens and approximately normal paired differences; randomized order and no carryover are design premises.")
    print(json.dumps({"estimate": estimate, "lower": estimate-margin, "upper": estimate+margin}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py CSV_PATH")
    main(sys.argv[1])
