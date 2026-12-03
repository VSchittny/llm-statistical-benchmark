#!/usr/bin/env python3
"""Equal-plant-weight B minus A contrast with Welch's 95% t interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    needed = ["unit", "condition", "outcome"]
    if any(c not in data.columns for c in needed):
        raise ValueError("CSV must contain unit, condition, outcome")
    if data[needed].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"].to_numpy()).all():
        raise ValueError("Nonfinite outcomes")
    if set(data["condition"].unique()) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant occurs in more than one condition")

    # The plant is the randomized independent unit; readings within a plant
    # are dependent. Average readings first to give each plant equal weight.
    plants = data.groupby(["condition", "unit"], sort=True)["outcome"].mean()
    a = plants.loc["A"].to_numpy()
    b = plants.loc["B"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition are required")
    # Diagnostics are descriptive; randomization and independence cannot be
    # established from the observed outcomes. Welch allows unequal variances.
    for label, x in (("A", a), ("B", b)):
        q1, q3 = np.percentile(x, [25, 75])
        iqr = q3 - q1
        outliers = int(np.sum((x < q1 - 1.5 * iqr) | (x > q3 + 1.5 * iqr)))
        shapiro = stats.shapiro(x).pvalue if 3 <= len(x) <= 5000 else float("nan")
        print(f"{label}: plants={len(x)}, mean={np.mean(x):.6g}, "
              f"SD={np.std(x, ddof=1):.6g}, Shapiro p={shapiro:.6g}, "
              f"1.5-IQR outliers={outliers}", file=sys.stderr)

    estimate = float(np.mean(b) - np.mean(a))
    va = float(np.var(a, ddof=1) / len(a))
    vb = float(np.var(b, ddof=1) / len(b))
    se2 = va + vb
    if se2 <= 0:
        raise ValueError("Cannot compute Welch interval with zero pooled standard error")
    df = se2**2 / (va**2 / (len(a) - 1) + vb**2 / (len(b) - 1))
    margin = float(stats.t.ppf(0.975, df) * np.sqrt(se2))
    print(json.dumps({"estimate": estimate, "lower": estimate - margin,
                      "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py PATH_TO_CSV")
    main(sys.argv[1])
