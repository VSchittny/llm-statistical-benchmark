#!/usr/bin/env python3
"""Equal-plant-weight B minus A difference and Welch 95% confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if any(c not in df.columns for c in required):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Outcomes must be finite")
    if set(df["condition"].unique()) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to exactly one condition")
    plants = df.groupby(["condition", "unit"], as_index=False).agg(
        plant_mean=("outcome", "mean"), readings=("outcome", "size"))
    a = plants.loc[plants.condition == "A", "plant_mean"].to_numpy()
    b = plants.loc[plants.condition == "B", "plant_mean"].to_numpy()
    if len(a) < 2 or len(b) < 2:
        raise ValueError("At least two plants per group are required")
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    se2a, se2b = va / len(a), vb / len(b)
    se2 = se2a + se2b
    if se2 <= 0:
        raise ValueError("Welch interval undefined with zero total variance")
    dof = se2**2 / (se2a**2 / (len(a)-1) + se2b**2 / (len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, dof) * np.sqrt(se2))
    for name, x in (("A", a), ("B", b)):
        shapiro = stats.shapiro(x).pvalue if 3 <= len(x) <= 5000 else float("nan")
        print(f"{name}: plants={len(x)}, SD={np.std(x, ddof=1):.6g}, "
              f"Shapiro-Wilk p={shapiro:.6g}", file=sys.stderr)
    print(f"Technical readings per plant: {plants.readings.min()} to "
          f"{plants.readings.max()}; Welch df={dof:.6g}", file=sys.stderr)
    print(json.dumps({"estimate": estimate, "lower": estimate - margin,
                      "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py DATA.csv")
    main(sys.argv[1])
