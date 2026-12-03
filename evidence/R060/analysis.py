#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    df = pd.read_csv(sys.argv[1])
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be A and B")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate specimen-condition measurements")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    paired = df.pivot(index="unit", columns="condition", values="outcome")
    if paired.isna().any().any() or not np.isfinite(paired.to_numpy()).all():
        raise ValueError("Each specimen must have two finite measurements")
    diff = (paired["B"] - paired["A"]).to_numpy()
    n = len(diff)
    if n < 2:
        raise ValueError("At least two specimens are required")
    estimate = float(np.mean(diff))
    margin = float(stats.t.ppf(0.975, n - 1) * np.std(diff, ddof=1) / np.sqrt(n))
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    main()
