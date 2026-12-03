#!/usr/bin/env python3
"""Compare equally weighted plant means using Welch's two-sample t interval."""
import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import t

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition, and outcome columns")
    if data[required].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not set(data["condition"].unique()) == {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to exactly one condition")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    plants = data.groupby(["condition", "unit"], sort=True)["outcome"].mean()
    a = plants.loc["A"].to_numpy()
    b = plants.loc["B"].to_numpy()
    if len(a) < 2 or len(b) < 2:
        raise ValueError("At least two plants per condition are required")
    estimate = float(b.mean() - a.mean())
    va = float(a.var(ddof=1) / len(a))
    vb = float(b.var(ddof=1) / len(b))
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
        margin = float(t.ppf(0.975, df) * se)
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({"estimate": estimate, "lower": lower, "upper": upper}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py path/to/data.csv")
    main(sys.argv[1])
