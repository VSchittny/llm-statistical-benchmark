#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py input.csv")
    df = pd.read_csv(sys.argv[1])
    required = {"unit", "condition", "outcome"}
    if not required.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome columns")
    if df[list(required)].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be exactly A and B")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate specimen-condition measurements")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Outcome values must be finite")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide[["A", "B"]].isna().any().any():
        raise ValueError("Each specimen must have both measurements")
    d = (wide["B"] - wide["A"]).to_numpy(dtype=float)
    n = len(d)
    if n < 2:
        raise ValueError("At least two complete pairs are required")
    estimate = float(np.mean(d))
    se = float(stats.sem(d))
    margin = float(stats.t.ppf(0.975, n - 1) * se)
    if n >= 3:
        shapiro = stats.shapiro(d)
        print(f"Complete pairs: {n}; difference SD: {np.std(d, ddof=1):.6g}; "
              f"Shapiro-Wilk W: {shapiro.statistic:.6g}, p: {shapiro.pvalue:.6g}")
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}))

if __name__ == "__main__":
    main()
