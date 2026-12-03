#!/usr/bin/env python3
"""Plant-weighted B minus A contrast and Welch 95% confidence interval.

Design: the independent experimental unit is the plant, randomly assigned
to A or B; technical readings within a plant are dependent. Equal-precision
readings are averaged within plants, and each plant has equal weight.
The estimand is the difference in mean plant outcome, B minus A.
We check data integrity and inspect group sample sizes, spread, ranges and
Shapiro-Wilk diagnostics for plant means. Random assignment and independence
across plants are design assumptions, not verifiable from the CSV.
Welch's t interval allows unequal plant-level variances; approximate
normality of group means is needed for the interval.
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py CSV_PATH")
    df = pd.read_csv(sys.argv[1])
    cols = ["unit", "condition", "outcome"]
    if not set(cols).issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, outcome")
    if df[cols].isna().any().any():
        raise ValueError("Missing required data")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Nonfinite outcome")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant occurs in multiple conditions")
    plant = df.groupby(["condition", "unit"], as_index=False)["outcome"].mean()
    a = plant.loc[plant.condition == "A", "outcome"].to_numpy()
    b = plant.loc[plant.condition == "B", "outcome"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition are required")
    for label, x in [("A", a), ("B", b)]:
        shapiro = stats.shapiro(x).pvalue if 3 <= len(x) <= 5000 else float("nan")
        print(f"{label}: plants={len(x)}, mean={np.mean(x):.6g}, "
              f"sd={np.std(x, ddof=1):.6g}, range=[{np.min(x):.6g}, "
              f"{np.max(x):.6g}], Shapiro p={shapiro:.6g}", file=sys.stderr)
    va = np.var(a, ddof=1) / len(a)
    vb = np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Zero estimated standard error; t interval undefined")
    df_w = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    delta = np.mean(b) - np.mean(a)
    margin = stats.t.ppf(0.975, df_w) * se
    print(json.dumps({"estimate": float(delta), "lower": float(delta - margin),
                      "upper": float(delta + margin)}, allow_nan=False))


if __name__ == "__main__":
    main()
