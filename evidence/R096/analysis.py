#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py CSV_PATH")
    data = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition and outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not data["condition"].isin(["A", "B"]).all():
        raise ValueError("Unexpected condition")
    if data.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate unit-condition measurements")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    paired = data.pivot(index="unit", columns="condition", values="outcome")
    if not {"A", "B"}.issubset(paired.columns) or paired[["A", "B"]].isna().any().any():
        raise ValueError("Every unit must have both A and B")
    differences = paired["B"].to_numpy() - paired["A"].to_numpy()
    n = len(differences)
    if n < 2:
        raise ValueError("At least two paired specimens are required")
    estimate = float(np.mean(differences))
    se = float(np.std(differences, ddof=1) / np.sqrt(n))
    margin = float(stats.t.ppf(0.975, n - 1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}))

if __name__ == "__main__":
    main()
