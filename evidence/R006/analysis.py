import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

def main():
    df = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if any(c not in df.columns for c in required):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing values in required columns")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected only conditions A and B")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate specimen-condition measurements")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Outcomes must be finite")
    paired = df.pivot(index="unit", columns="condition", values="outcome")
    if paired.isna().any().any() or len(paired) < 2:
        raise ValueError("At least two complete specimen pairs are required")
    d = (paired["B"] - paired["A"]).to_numpy()
    estimate = float(np.mean(d))
    se = float(stats.sem(d))
    margin = float(stats.t.ppf(0.975, len(d) - 1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    main()
