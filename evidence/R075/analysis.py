#!/usr/bin/env python3
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py CSV_PATH")
    df = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(df.columns) or df[required].isna().any().any():
        raise ValueError("Required columns must be present and nonmissing")
    if not df["condition"].isin(["A", "B"]).all():
        raise ValueError("Conditions must be A or B")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each unit must belong to one condition")
    plants = df.groupby(["unit", "condition"], as_index=False)["outcome"].mean()
    a = plants.loc[plants["condition"] == "A", "outcome"].to_numpy()
    b = plants.loc[plants["condition"] == "B", "outcome"].to_numpy()
    if len(a) < 2 or len(b) < 2:
        raise ValueError("At least two plants per condition are required")
    estimate = float(b.mean() - a.mean())
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df_welch = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = stats.t.ppf(0.975, df_welch) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({"estimate": estimate, "lower": float(lower), "upper": float(upper)}, allow_nan=False))

if __name__ == "__main__":
    main()
