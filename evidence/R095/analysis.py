#!/usr/bin/env python3
"""Paired specimen analysis: python analysis.py data.csv."""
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
        raise ValueError("Duplicate specimen-condition measurements")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide[["A", "B"]].isna().any().any():
        raise ValueError("Every specimen must have both conditions")
    d = (wide["B"] - wide["A"]).to_numpy(dtype=float)
    n = len(d)
    if n < 2:
        raise ValueError("At least two complete specimens required")
    mean = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    half = float(stats.t.ppf(0.975, n-1) * sd / np.sqrt(n))
    print("Design: specimens independent by assumption; A and B paired within specimens.")
    print("Complete pairs: {}; difference SD: {:.8g}; range: [{:.8g}, {:.8g}]".format(n, sd, d.min(), d.max()))
    if 3 <= n <= 5000:
        s = stats.shapiro(d)
        print("Shapiro-Wilk of paired differences: W={:.6g}, p={:.6g}".format(s.statistic, s.pvalue))
    print("Paired t interval assumes independent specimens and approximately normal differences (or adequate large-sample approximation).")
    print(json.dumps({"estimate": mean, "lower": mean-half, "upper": mean+half}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py data.csv")
    main(sys.argv[1])
