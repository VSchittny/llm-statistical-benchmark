#!/usr/bin/env python3
"""Paired mean B - A and two-sided 95% Student t confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = {"unit", "condition", "outcome"}
    if not required.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[list(required)].isna().any().any():
        raise ValueError("Missing values in required columns")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate specimen-condition measurements")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Non-finite outcomes")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide[["A", "B"]].isna().any().any():
        raise ValueError("Incomplete specimen pair")
    d = (wide["B"] - wide["A"]).to_numpy()
    n = len(d)
    if n < 2:
        raise ValueError("At least two pairs are required")
    mean = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    half = float(stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n))
    q1, q3 = np.percentile(d, [25, 75])
    iqr = q3 - q1
    outliers = int(np.sum((d < q1 - 1.5 * iqr) | (d > q3 + 1.5 * iqr)))
    print(f"Pairs: {n}; difference SD: {sd:.6g}; 1.5-IQR outliers: {outliers}")
    if 3 <= n <= 5000:
        print(f"Shapiro-Wilk normality diagnostic p: {stats.shapiro(d).pvalue:.6g}")
    print("Independence between specimens and randomization are design assumptions, not verified by the data.")
    print(json.dumps({"estimate": mean, "lower": mean - half, "upper": mean + half}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py path/to/data.csv")
    main(sys.argv[1])
