#!/usr/bin/env python3
"""Plant-level Welch analysis of treatment B minus control A."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    print("Plan: plants are the randomized, independent experimental units; "
          "readings within a plant are dependent. Target: B minus A in mean "
          "plant outcome, equally weighting plants. Average readings per plant; "
          "use a two-sided Welch t interval, allowing unequal plant variances. "
          "Check data integrity, sample sizes, plant-mean distributions and outliers; "
          "randomization/independence and outcome-independent reading counts rely on the design.")
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns) or data[required].isna().any().any():
        raise ValueError("Missing required columns or values")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Nonfinite outcome")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant appears in multiple conditions")
    plant = data.groupby(["condition", "unit"], as_index=False).agg(
        mean=("outcome", "mean"), readings=("outcome", "size"))
    groups = {}
    for group in ("A", "B"):
        x = plant.loc[plant.condition == group, "mean"].to_numpy()
        counts = plant.loc[plant.condition == group, "readings"]
        if len(x) < 3:
            raise ValueError("At least three plants per condition required")
        groups[group] = x
        q1, q3 = np.quantile(x, [0.25, 0.75])
        iqr = q3 - q1
        outliers = int(np.sum((x < q1 - 1.5 * iqr) | (x > q3 + 1.5 * iqr)))
        print(f"{group}: plants={len(x)}, readings per plant={counts.min()}..{counts.max()}, "
              f"mean={x.mean():.6g}, SD={x.std(ddof=1):.6g}, "
              f"Shapiro p={stats.shapiro(x).pvalue:.6g}, IQR outliers={outliers}")
    a, b = groups["A"], groups["B"]
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Zero standard error; t interval undefined")
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df) * se)
    print(f"Welch degrees of freedom: {df:.6g}")
    print(json.dumps({"estimate": estimate, "lower": estimate - margin,
                      "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py DATA.csv")
    main(sys.argv[1])
