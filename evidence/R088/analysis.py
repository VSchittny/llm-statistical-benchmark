#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    df = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if any(c not in df.columns for c in required):
        raise ValueError("CSV must include unit, condition and outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing unit, condition or outcome")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcome must be finite")
    if set(df["condition"].unique()) != {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant appears in multiple conditions")
    plants = df.groupby(["condition", "unit"], sort=True)["outcome"].mean().reset_index()
    a = plants.loc[plants.condition == "A", "outcome"].to_numpy()
    b = plants.loc[plants.condition == "B", "outcome"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition required")
    print("Plant counts A, B:", len(a), len(b))
    print("Plant mean standard deviations A, B:", np.std(a, ddof=1), np.std(b, ddof=1))
    for name, arr in (("A", a), ("B", b)):
        if 3 <= len(arr) <= 5000:
            print("Shapiro-Wilk plant means", name, "p =", stats.shapiro(arr).pvalue)
    estimate = float(np.mean(b) - np.mean(a))
    va = float(np.var(a, ddof=1) / len(a))
    vb = float(np.var(b, ddof=1) / len(b))
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Welch interval undefined when both group variances are zero")
    df_w = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    margin = float(stats.t.ppf(0.975, df_w) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate-margin, "upper": estimate+margin}))

if __name__ == "__main__":
    main()
