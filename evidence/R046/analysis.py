import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py DATA.csv")
    data = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition and outcome columns")
    if data[required].isna().any().any():
        raise ValueError("Missing values are not allowed")
    if not data["condition"].isin(["A", "B"]).all():
        raise ValueError("Conditions must be A or B")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    pairs = data.pivot(index="unit", columns="condition", values="outcome")
    if set(pairs.columns) != {"A", "B"} or pairs.isna().any().any():
        raise ValueError("Each unit must have exactly one measurement under each condition")
    diff = pairs["B"] - pairs["A"]
    n = len(diff)
    if n < 2:
        raise ValueError("At least two paired specimens are required")
    estimate = float(diff.mean())
    se = float(diff.std(ddof=1) / np.sqrt(n))
    margin = float(stats.t.ppf(0.975, n - 1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    main()
