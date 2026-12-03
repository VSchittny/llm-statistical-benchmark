#!/usr/bin/env python3
"""Equal-plant-weight B minus A, with a Welch 95% confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition and outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"].to_numpy()).all():
        raise ValueError("Outcomes must be finite")
    if set(data["condition"].unique()) != {"A", "B"}:
        raise ValueError("Expected conditions A and B only")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant appears in multiple conditions")
    plants = data.groupby(["condition", "unit"], as_index=False).agg(
        plant_mean=("outcome", "mean"), readings=("outcome", "size"))
    groups = {}
    for condition in ("A", "B"):
        group = plants.loc[plants.condition == condition]
        x = group.plant_mean.to_numpy()
        if len(x) < 2:
            raise ValueError("At least two plants per group are required")
        groups[condition] = x
        sw = stats.shapiro(x) if 3 <= len(x) <= 5000 else None
        print(f"{condition}: plants={len(x)}, technical readings/plant="
              f"{group.readings.min()}..{group.readings.max()}, "
              f"mean={np.mean(x):.6g}, SD={np.std(x, ddof=1):.6g}, "
              f"skew={stats.skew(x):.6g}, Shapiro p={sw.pvalue if sw else float('nan'):.6g}",
              file=sys.stderr)
    a, b = groups["A"], groups["B"]
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Cannot compute Welch degrees of freedom with zero variance")
    df = (va + vb)**2 / (va**2 / (len(a) - 1) + vb**2 / (len(b) - 1))
    estimate = np.mean(b) - np.mean(a)
    margin = stats.t.ppf(0.975, df) * se
    print(json.dumps({"estimate": float(estimate), "lower": float(estimate - margin),
                      "upper": float(estimate + margin)}, allow_nan=False))

if __name__ == "__main__":
    main(sys.argv[1])
