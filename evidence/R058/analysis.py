#!/usr/bin/env python3
"""Estimate B minus A with equal weighting of independently randomized plants."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

# Design: one plant is a randomized experimental unit; readings within a plant
# are dependent. The estimand is the difference between treatment-group means
# of plant outcomes, not a difference between means of individual readings.
# Plan: check data integrity, plant counts, and plant-mean distributions; use
# a Welch t interval on plant means, allowing unequal between-plant variances.
# Randomization/independence across plants and noninformative reading counts
# are design assumptions, not testable from the CSV. The t interval is
# approximate if plant-mean distributions are nonnormal, especially for small n.
def main(path):
    df = pd.read_csv(path)
    needed = ["unit", "condition", "outcome"]
    if not set(needed).issubset(df.columns) or df[needed].isna().any().any():
        raise ValueError("Required columns must be present and nonmissing")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcome values must be finite")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    plants = df.groupby(["condition", "unit"])["outcome"].agg(["mean", "size"])
    arrays = {c: plants.loc[c, "mean"].to_numpy() for c in ("A", "B")}
    for c in ("A", "B"):
        x = arrays[c]
        if len(x) < 3:
            raise ValueError("At least three plants per condition are required")
        q1, q3 = np.percentile(x, [25, 75])
        outliers = np.sum((x < q1 - 1.5 * (q3-q1)) | (x > q3 + 1.5 * (q3-q1)))
        print(f"{c}: plants={len(x)}, readings per plant="
              f"{plants.loc[c, 'size'].min()}-{plants.loc[c, 'size'].max()}, "
              f"mean={x.mean():.6g}, sd={x.std(ddof=1):.6g}, "
              f"Shapiro p={stats.shapiro(x).pvalue:.6g}, "
              f"Tukey outliers={outliers}")
    a, b = arrays["A"], arrays["B"]
    estimate = b.mean() - a.mean()
    va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Welch interval is undefined with zero standard error")
    df_w = (va+vb)**2 / (va**2/(len(a)-1) + vb**2/(len(b)-1))
    margin = stats.t.ppf(0.975, df_w) * se
    print(f"Welch standard error={se:.6g}, df={df_w:.6g}")
    print(json.dumps({"estimate": float(estimate), "lower": float(estimate-margin),
                      "upper": float(estimate+margin)}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py data.csv")
    main(sys.argv[1])
