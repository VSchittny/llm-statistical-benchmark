#!/usr/bin/env python3
"""Equal-plant-weighted B minus A difference and Welch 95% confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    if not {"unit", "condition", "outcome"}.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, outcome")
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Nonfinite outcome")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B only")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant appears in multiple conditions")
    plants = df.groupby(["unit", "condition"], as_index=False).agg(
        plant_mean=("outcome", "mean"), readings=("outcome", "size"))
    a = plants.loc[plants.condition == "A", "plant_mean"].to_numpy()
    b = plants.loc[plants.condition == "B", "plant_mean"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per group are needed")
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se2 = va + vb
    if se2 <= 0:
        raise ValueError("Zero estimated standard error")
    df_w = se2**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df_w) * np.sqrt(se2))
    for label, values in (("A", a), ("B", b)):
        print(f"{label}: plants={len(values)}, mean={np.mean(values):.6g}, "
              f"SD={np.std(values, ddof=1):.6g}, skew={stats.skew(values):.3g}, "
              f"Shapiro p={stats.shapiro(values).pvalue:.3g}", file=sys.stderr)
    print(json.dumps({"estimate": estimate, "lower": estimate-margin,
                      "upper": estimate+margin}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py CSV_PATH")
    main(sys.argv[1])
