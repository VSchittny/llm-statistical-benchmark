#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main():
    df = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if df[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if not df["condition"].isin(["A", "B"]).all():
        raise ValueError("Conditions must be A or B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant belongs to more than one condition")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    plant = df.groupby(["condition", "unit"], as_index=False)["outcome"].mean()
    a = plant.loc[plant.condition == "A", "outcome"].to_numpy()
    b = plant.loc[plant.condition == "B", "outcome"].to_numpy()
    if len(a) < 2 or len(b) < 2:
        raise ValueError("Need at least two plants per condition")
    estimate = b.mean() - a.mean()
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df_welch = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = t.ppf(0.975, df_welch) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({"estimate": float(estimate), "lower": float(lower), "upper": float(upper)}, allow_nan=False))

if __name__ == "__main__":
    main()
