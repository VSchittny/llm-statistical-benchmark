#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    if not {"unit", "condition", "outcome"}.issubset(data.columns):
        raise ValueError("CSV must contain unit, condition, and outcome columns")
    if data[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing values are not permitted")
    if not data["condition"].isin(["A", "B"]).all():
        raise ValueError("Conditions must be A or B")
    if data.duplicated(["unit", "condition"]).any():
        raise ValueError("Each unit must have one observation per condition")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    pairs = data.pivot(index="unit", columns="condition", values="outcome")
    if not {"A", "B"}.issubset(pairs.columns) or pairs[["A", "B"]].isna().any().any():
        raise ValueError("Every unit must have both conditions")
    diff = pairs["B"].to_numpy() - pairs["A"].to_numpy()
    if len(diff) < 2:
        raise ValueError("At least two complete pairs are required")
    estimate = float(np.mean(diff))
    se = float(np.std(diff, ddof=1) / np.sqrt(len(diff)))
    margin = float(stats.t.ppf(0.975, len(diff) - 1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    main(sys.argv[1])
