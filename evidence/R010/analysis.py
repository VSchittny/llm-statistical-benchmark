#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    df = pd.read_csv(sys.argv[1])
    if not {"unit", "condition", "outcome"}.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing data are not permitted")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be A and B")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Each specimen must be measured once per condition")
    pairs = df.pivot(index="unit", columns="condition", values="outcome")
    if pairs.isna().any().any() or len(pairs) < 2:
        raise ValueError("At least two complete pairs are required")
    d = (pairs["B"] - pairs["A"]).to_numpy()
    estimate = float(np.mean(d))
    margin = float(stats.t.ppf(0.975, len(d)-1) * stats.sem(d))
    print(json.dumps({"estimate": estimate, "lower": estimate-margin, "upper": estimate+margin}))

if __name__ == "__main__":
    main()
