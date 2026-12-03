#!/usr/bin/env python3
"""Equal-plant-weight treatment contrast with Welch confidence interval."""
import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

def main():
    print("Plan: plants are independently randomized experimental units; readings within a plant are dependent technical replicates. Average readings within plant, then estimate mean(B)-mean(A) with equal plant weights. Use a Welch t interval allowing unequal plant-level variances; inspect plant-level distributions and sample sizes. Random assignment supports between-plant independence; approximate normality of the estimator is needed for the t interval.")
    d = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(d.columns) or d[required].isna().any().any():
        raise ValueError("Required columns must exist and contain no missing values")
    d["outcome"] = pd.to_numeric(d["outcome"], errors="raise")
    if not np.isfinite(d["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if set(d["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (d.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    plant = d.groupby(["unit", "condition"], as_index=False).agg(
        outcome=("outcome", "mean"), readings=("outcome", "size"))
    groups = {}
    for c in ("A", "B"):
        x = plant.loc[plant["condition"] == c, "outcome"].to_numpy()
        if len(x) < 3:
            raise ValueError("At least 3 plants per condition required")
        groups[c] = x
        q1, q3 = np.quantile(x, [0.25, 0.75])
        extreme = np.sum((x < q1 - 1.5 * (q3-q1)) | (x > q3 + 1.5 * (q3-q1)))
        counts = plant.loc[plant["condition"] == c, "readings"]
        print(f"{c}: n={len(x)}, mean={np.mean(x):.6g}, SD={np.std(x, ddof=1):.6g}, "
              f"readings/plant={counts.min()}-{counts.max()}, Shapiro p={stats.shapiro(x).pvalue:.4g}, "
              f"IQR-rule outliers={extreme}")
    a, b = groups["A"], groups["B"]
    va, vb = np.var(a, ddof=1)/len(a), np.var(b, ddof=1)/len(b)
    se = np.sqrt(va+vb)
    df = (va+vb)**2/(va**2/(len(a)-1)+vb**2/(len(b)-1))
    estimate = np.mean(b)-np.mean(a)
    margin = stats.t.ppf(.975, df)*se
    print(f"Welch df={df:.6g}; independent plants and representative randomization are design assumptions, not empirically testable.")
    print(json.dumps({"estimate": float(estimate), "lower": float(estimate-margin), "upper": float(estimate+margin)}))

if __name__ == "__main__":
    main()
