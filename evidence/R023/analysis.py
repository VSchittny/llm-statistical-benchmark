#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be A and B")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if data.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate specimen-condition measurements")
    pairs = data.pivot(index="unit", columns="condition", values="outcome")
    if pairs[["A", "B"]].isna().any().any():
        raise ValueError("All specimens must have both measurements")
    diff = (pairs["B"] - pairs["A"]).to_numpy()
    n = len(diff)
    if n < 2:
        raise ValueError("At least two specimens are required")
    estimate = float(np.mean(diff))
    se = float(stats.sem(diff))
    margin = float(stats.t.ppf(0.975, n - 1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate - margin,
                      "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    main(sys.argv[1])
