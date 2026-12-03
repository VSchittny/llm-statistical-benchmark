#!/usr/bin/env python3
import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: analysis.py CSV_PATH")
    np.random.seed(20250308)  # fixed for reproducibility; analysis is deterministic
    data = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(data.columns) or data[required].isna().any().any():
        raise ValueError("Required columns must be present and nonmissing")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to exactly one condition")
    plants = data.groupby(["unit", "condition"], as_index=False).agg(
        mean=("outcome", "mean"), readings=("outcome", "size"))
    a = plants.loc[plants.condition == "A", "mean"].to_numpy()
    b = plants.loc[plants.condition == "B", "mean"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per group are required")
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    se2 = va / len(a) + vb / len(b)
    if se2 <= 0:
        raise ValueError("Standard error must be positive")
    df = se2**2 / ((va / len(a))**2 / (len(a)-1) + (vb / len(b))**2 / (len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df) * np.sqrt(se2))
    for name, x in [("A", a), ("B", b)]:
        p = stats.shapiro(x).pvalue if 3 <= len(x) <= 5000 else float("nan")
        print(f"{name}: plants={len(x)}, mean={np.mean(x):.6g}, "
              f"SD={np.std(x, ddof=1):.6g}, Shapiro p={p:.4g}", file=sys.stderr)
    print(f"Readings per plant: {plants.readings.min()} to {plants.readings.max()}; "
          f"Welch df={df:.4g}. Independence follows from plant randomization; "
          "normality diagnostics are not definitive.", file=sys.stderr)
    print(json.dumps({"estimate": estimate, "lower": estimate-margin,
                      "upper": estimate+margin}, allow_nan=False))

if __name__ == "__main__":
    main()
