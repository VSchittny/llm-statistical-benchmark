#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    data = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition, and outcome columns")
    if data[required].isna().any().any():
        raise ValueError("Missing values are not allowed")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be A and B")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if data.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate unit-condition measurements")
    paired = data.pivot(index="unit", columns="condition", values="outcome")
    if paired.isna().any().any() or len(paired) < 2:
        raise ValueError("Each unit must have both conditions; at least two units required")
    diff = paired["B"].to_numpy() - paired["A"].to_numpy()
    estimate = float(np.mean(diff))
    se = float(stats.sem(diff))
    margin = float(stats.t.ppf(0.975, len(diff)-1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate-margin, "upper": estimate+margin}, allow_nan=False))

if __name__ == "__main__":
    main()
