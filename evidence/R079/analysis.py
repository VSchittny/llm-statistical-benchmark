#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main():
    data = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if data[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if not data["condition"].isin(["A", "B"]).all():
        raise ValueError("Unexpected condition")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    means = data.groupby(["condition", "unit"])["outcome"].mean()
    a = means.loc["A"].to_numpy(dtype=float)
    b = means.loc["B"].to_numpy(dtype=float)
    if len(a) < 2 or len(b) < 2:
        raise ValueError("At least two plants per condition are required")
    estimate = float(b.mean() - a.mean())
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    margin = t.ppf(0.975, df) * se
    print(json.dumps({"estimate": estimate, "lower": float(estimate-margin),
                      "upper": float(estimate+margin)}, allow_nan=False))

if __name__ == "__main__":
    main()
