#!/usr/bin/env python3
import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py CSV_PATH")
    df = pd.read_csv(sys.argv[1])
    required = {"unit", "condition", "outcome"}
    if not required.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[list(required)].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not df["condition"].isin(["A", "B"]).all():
        raise ValueError("Conditions must be A or B")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Each unit-condition pair must occur once")
    paired = df.pivot(index="unit", columns="condition", values="outcome")
    if not {"A", "B"}.issubset(paired.columns) or paired[["A", "B"]].isna().any().any():
        raise ValueError("Each unit must have both A and B")
    differences = (paired["B"] - paired["A"]).to_numpy()
    n = len(differences)
    if n < 2:
        raise ValueError("At least two paired specimens are required")
    estimate = float(np.mean(differences))
    margin = float(stats.t.ppf(0.975, n - 1) * stats.sem(differences))
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    main()
