#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main():
    df = pd.read_csv(sys.argv[1])
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not df["condition"].isin(["A", "B"]).all():
        raise ValueError("Unexpected condition")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Non-finite outcome")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if set(wide.columns) != {"A", "B"} or wide.isna().any().any():
        raise ValueError("Each unit must have one measurement per condition")
    diff = wide["B"] - wide["A"]
    n = len(diff)
    if n < 2:
        raise ValueError("At least two pairs are required")
    estimate = float(diff.mean())
    margin = float(t.ppf(0.975, n - 1) * diff.std(ddof=1) / np.sqrt(n))
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    main()
