#!/usr/bin/env python3
"""Paired mean B-minus-A analysis; run: python analysis.py data.csv."""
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
    df = df[required].copy()
    if df.isna().any().any() or set(df["condition"]) != {"A", "B"}:
        raise ValueError("Missing values or unexpected conditions")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Outcome must be finite")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate unit-condition measurements")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide[["A", "B"]].isna().any().any() or len(wide) < 2:
        raise ValueError("Each unit must have both conditions; at least two units required")
    d = (wide["B"] - wide["A"]).to_numpy()
    n = len(d)
    mean = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    q1, q3 = np.quantile(d, [0.25, 0.75])
    outliers = int(np.sum((d < q1 - 1.5*(q3-q1)) | (d > q3 + 1.5*(q3-q1))))
    print(f"Paired specimens: {n}; difference SD: {sd:.6g}; IQR-rule outliers: {outliers}")
    if 3 <= n <= 5000 and sd > 0:
        print(f"Shapiro-Wilk normality diagnostic: p={stats.shapiro(d).pvalue:.6g}")
    print("Independence between specimens is a design assumption, not verifiable from these data.")
    margin = float(stats.t.ppf(0.975, n-1) * sd / np.sqrt(n))
    print(json.dumps({"estimate": mean, "lower": mean-margin, "upper": mean+margin}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py data.csv")
    main(sys.argv[1])
