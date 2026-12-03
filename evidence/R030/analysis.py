#!/usr/bin/env python3
"""Compare equally weighted plant means, B minus A, using Welch's t interval."""
import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    required = {"unit", "condition", "outcome"}
    if not required.issubset(data.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if data[list(required)].isna().any().any():
        raise ValueError("Missing values in required columns")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"].to_numpy()).all():
        raise ValueError("Non-finite outcome")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant appears in multiple conditions")

    plants = data.groupby(["condition", "unit"], as_index=False).agg(
        outcome=("outcome", "mean"), readings=("outcome", "size"))
    groups = {}
    for label in ("A", "B"):
        group = plants.loc[plants["condition"] == label]
        x = group["outcome"].to_numpy(dtype=float)
        if len(x) < 3:
            raise ValueError("Need at least three plants per condition")
        groups[label] = x
        q1, q3 = np.quantile(x, [0.25, 0.75])
        iqr = q3 - q1
        outliers = int(((x < q1 - 1.5 * iqr) | (x > q3 + 1.5 * iqr)).sum())
        print(f"{label}: plants={len(x)}, readings/plant={group['readings'].min()}-{group['readings'].max()}, "
              f"mean={np.mean(x):.6g}, SD={np.std(x, ddof=1):.6g}, "
              f"Shapiro p={stats.shapiro(x).pvalue:.6g}, IQR outliers={outliers}")
    a, b = groups["A"], groups["B"]
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Both group variances are zero; Welch interval is undefined")
    df = (va + vb)**2 / (va**2 / (len(a) - 1) + vb**2 / (len(b) - 1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df) * se)
    print(f"Welch SE={se:.8g}, df={df:.8g}")
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin},
                     allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py data.csv")
    main(sys.argv[1])
