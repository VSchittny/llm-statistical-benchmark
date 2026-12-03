#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not data["condition"].isin(["A", "B"]).all():
        raise ValueError("Conditions must be A or B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to exactly one condition")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    plants = data.groupby(["condition", "unit"], as_index=False)["outcome"].mean()
    a = plants.loc[plants.condition == "A", "outcome"].to_numpy()
    b = plants.loc[plants.condition == "B", "outcome"].to_numpy()
    if len(a) < 2 or len(b) < 2:
        raise ValueError("At least two plants per condition are required")
    estimate = float(b.mean() - a.mean())
    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = t.ppf(0.975, df) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({"estimate": estimate, "lower": float(lower), "upper": float(upper)}))

if __name__ == "__main__":
    main(sys.argv[1])
