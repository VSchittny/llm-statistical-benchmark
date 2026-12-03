#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main(path):
    df = pd.read_csv(path)
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing required data")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must have one condition")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    means = df.groupby(["condition", "unit"])["outcome"].mean()
    a = means.loc["A"].to_numpy()
    b = means.loc["B"].to_numpy()
    if len(a) < 2 or len(b) < 2:
        raise ValueError("At least two plants per condition are required")
    estimate = float(b.mean() - a.mean())
    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df_welch = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = t.ppf(0.975, df_welch) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({"estimate": estimate, "lower": float(lower), "upper": float(upper)}, allow_nan=False))

if __name__ == "__main__":
    main(sys.argv[1])
