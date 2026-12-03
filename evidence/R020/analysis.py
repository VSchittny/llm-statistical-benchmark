#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py CSV_PATH")
    df = pd.read_csv(sys.argv[1])
    if not {"unit", "condition", "outcome"}.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing values are not allowed")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be A and B")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Each unit-condition pair must occur once")
    paired = df.pivot(index="unit", columns="condition", values="outcome")
    if paired.isna().any().any() or len(paired) < 2:
        raise ValueError("At least two complete pairs are required")
    diff = (paired["B"] - paired["A"]).to_numpy()
    estimate = float(np.mean(diff))
    se = float(np.std(diff, ddof=1) / np.sqrt(len(diff)))
    margin = float(stats.t.ppf(0.975, len(diff)-1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate - margin,
                      "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    main()
