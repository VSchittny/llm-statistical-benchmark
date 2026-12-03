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
        raise ValueError("CSV must include unit, condition, and outcome")
    if df[list(required)].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not set(df["condition"]).issubset({"A", "B"}):
        raise ValueError("Unexpected condition")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate unit-condition measurements")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Nonfinite outcomes")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if not {"A", "B"}.issubset(wide.columns) or wide[["A", "B"]].isna().any().any():
        raise ValueError("All specimens must have both conditions")
    diff = (wide["B"] - wide["A"]).to_numpy()
    n = len(diff)
    if n < 2:
        raise ValueError("At least two pairs required")
    mean = float(np.mean(diff))
    se = float(np.std(diff, ddof=1) / np.sqrt(n))
    critical = float(stats.t.ppf(0.975, n - 1))
    print(json.dumps({"estimate": mean, "lower": mean-critical*se, "upper": mean+critical*se}))

if __name__ == "__main__":
    main()
