#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main():
    df = pd.read_csv(sys.argv[1])
    if not {"unit", "condition", "outcome"}.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition and outcome columns")
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing values in required columns")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to exactly one condition")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    plants = df.groupby(["condition", "unit"], as_index=False)["outcome"].mean()
    a = plants.loc[plants.condition == "A", "outcome"].to_numpy()
    b = plants.loc[plants.condition == "B", "outcome"].to_numpy()
    if len(a) < 2 or len(b) < 2:
        raise ValueError("At least two plants per condition are required")
    estimate = b.mean() - a.mean()
    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)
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
