#!/usr/bin/env python3
"""Plant-weighted comparison of randomized treatment groups."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    # Plan: Plants are independently randomized units; technical readings
    # within a plant are dependent. The estimand is B minus A in mean plant
    # outcome, with equal weight for each plant. Average technical readings
    # within plants, then use an independent-groups Welch t interval, which
    # permits unequal group variances. Check plant assignment, missingness,
    # sample sizes, and distributional shape/outliers of plant means.
    np.random.seed(20260314)
    df = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if any(col not in df for col in required):
        raise ValueError("Required columns: unit, condition, outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Non-finite outcome")
    if set(df.condition.unique()) != {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (df.groupby("unit").condition.nunique() != 1).any():
        raise ValueError("A plant occurs in multiple conditions")
    plant = df.groupby(["unit", "condition"], as_index=False).agg(
        outcome=("outcome", "mean"), readings=("outcome", "size"))
    groups = {c: plant.loc[plant.condition == c, "outcome"].to_numpy()
              for c in ("A", "B")}
    for c, x in groups.items():
        if len(x) < 3:
            raise ValueError("At least three plants per group are required")
        q1, q3 = np.quantile(x, [0.25, 0.75])
        iqr = q3 - q1
        outliers = int(np.sum((x < q1 - 1.5*iqr) | (x > q3 + 1.5*iqr)))
        print(f"{c}: plants={len(x)}, mean={x.mean():.8g}, "
              f"sd={x.std(ddof=1):.8g}, Shapiro p={stats.shapiro(x).pvalue:.6g}, "
              f"Tukey outliers={outliers}")
    print("Readings per plant:", plant.readings.value_counts().sort_index().to_dict())
    a, b = groups["A"], groups["B"]
    va, vb = np.var(a, ddof=1)/len(a), np.var(b, ddof=1)/len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Zero standard error; Welch interval undefined")
    dfw = (va + vb)**2 / (va**2/(len(a)-1) + vb**2/(len(b)-1))
    estimate = np.mean(b) - np.mean(a)
    margin = stats.t.ppf(0.975, dfw) * se
    print(f"Welch degrees of freedom: {dfw:.8g}")
    print(json.dumps({"estimate": float(estimate), "lower": float(estimate-margin),
                      "upper": float(estimate+margin)}, allow_nan=False))

if __name__ == "__main__":
    main()
