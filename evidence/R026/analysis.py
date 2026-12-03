#!/usr/bin/env python3
"""Plant-weighted B minus A with a Welch 95% confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition and outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing values in required columns")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Non-finite outcomes")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to exactly one condition")
    plant = data.groupby(["unit", "condition"], as_index=False)["outcome"].mean()
    a = plant.loc[plant.condition == "A", "outcome"].to_numpy()
    b = plant.loc[plant.condition == "B", "outcome"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per group are required")
    va, vb = np.var(a, ddof=1)/len(a), np.var(b, ddof=1)/len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Welch confidence interval undefined with zero standard error")
    df = (va + vb)**2 / (va**2/(len(a)-1) + vb**2/(len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate-margin, "upper": estimate+margin}))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py DATA.csv")
    main(sys.argv[1])
