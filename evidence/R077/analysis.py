#!/usr/bin/env python3
"""Equal-plant-weight B minus A estimate with a Welch 95% confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(df.columns):
        raise ValueError("CSV must contain unit, condition and outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing unit, condition or outcome")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Nonfinite outcomes")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to exactly one condition")
    plants = df.groupby(["unit", "condition"], as_index=False)["outcome"].mean()
    a = plants.loc[plants["condition"] == "A", "outcome"].to_numpy()
    b = plants.loc[plants["condition"] == "B", "outcome"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition are required")
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Welch interval is undefined for zero standard error")
    dof = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = stats.t.ppf(0.975, dof) * se
    for label, values in (("A", a), ("B", b)):
        print(f"{label}: plants={len(values)}, SD={np.std(values, ddof=1):.6g}, "
              f"Shapiro p={stats.shapiro(values).pvalue:.6g}" if 3 <= len(values) <= 5000
              else f"{label}: plants={len(values)}", file=sys.stderr)
    print(json.dumps({"estimate": estimate, "lower": float(estimate-margin),
                      "upper": float(estimate+margin)}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py CSV_PATH")
    main(sys.argv[1])
