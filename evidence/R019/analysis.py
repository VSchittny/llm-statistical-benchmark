#!/usr/bin/env python3
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

def main():
    data = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if data[required].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not set(data["condition"].unique()) == {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each unit must belong to one condition")
    plants = data.groupby(["condition", "unit"], as_index=False)["outcome"].mean()
    a = plants.loc[plants.condition == "A", "outcome"].to_numpy(dtype=float)
    b = plants.loc[plants.condition == "B", "outcome"].to_numpy(dtype=float)
    if len(a) < 2 or len(b) < 2 or not np.isfinite(np.r_[a, b]).all():
        raise ValueError("Each group needs at least two finite plant means")
    estimate = np.mean(b) - np.mean(a)
    va = np.var(a, ddof=1) / len(a)
    vb = np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
        margin = stats.t.ppf(0.975, df) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({"estimate": float(estimate), "lower": float(lower), "upper": float(upper)}, allow_nan=False))

if __name__ == "__main__":
    main()
