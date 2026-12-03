#!/usr/bin/env python3
"""Estimate the mean paired B-minus-A change with a two-sided t interval."""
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
        raise ValueError("Missing unit, condition, or outcome")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate unit-condition measurement")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Nonfinite outcome")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide[["A", "B"]].isna().any().any():
        raise ValueError("Incomplete specimen pairs")
    d = (wide["B"] - wide["A"]).to_numpy(dtype=float)
    n = len(d)
    if n < 2:
        raise ValueError("At least two complete pairs are required")
    mean = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    half = float(stats.t.ppf(0.975, n-1) * sd / np.sqrt(n))
    skew = float(stats.skew(d)) if sd > 0 and n >= 3 else None
    shapiro_p = float(stats.shapiro(d).pvalue) if 3 <= n <= 5000 and sd > 0 else None
    print(f"Complete pairs: {n}; difference SD: {sd}; skew: {skew}; Shapiro-Wilk p: {shapiro_p}")
    print("Independence between specimens and randomized order are design assumptions, not testable from these columns.")
    print(json.dumps({"estimate": mean, "lower": mean-half, "upper": mean+half}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py DATA.csv")
    main(sys.argv[1])
