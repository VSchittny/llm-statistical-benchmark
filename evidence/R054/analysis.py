#!/usr/bin/env python3
"""Estimate the paired mean change B minus A with a Student t interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    np.random.seed(2025)
    df = pd.read_csv(path)
    required = {"unit", "condition", "outcome"}
    if not required.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[list(required)].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be exactly A and B")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Outcomes must be finite")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Repeated unit-condition measurement")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide[["A", "B"]].isna().any().any():
        raise ValueError("Every unit must have exactly one measurement per condition")
    diff = (wide["B"] - wide["A"]).to_numpy(dtype=float)
    n = len(diff)
    if n < 2:
        raise ValueError("At least two pairs are required")
    mean = float(np.mean(diff))
    sd = float(np.std(diff, ddof=1))
    critical = float(stats.t.ppf(0.975, n - 1))
    margin = critical * sd / np.sqrt(n)
    q1, q3 = np.percentile(diff, [25, 75])
    iqr = q3 - q1
    outliers = int(((diff < q1 - 1.5 * iqr) | (diff > q3 + 1.5 * iqr)).sum())
    shapiro = float(stats.shapiro(diff).pvalue) if 3 <= n <= 5000 else None
    print(json.dumps({"n_pairs": n, "difference_sd": sd,
                      "shapiro_p": shapiro, "iqr_rule_outliers": outliers}))
    print(json.dumps({"estimate": mean, "lower": float(mean - margin),
                      "upper": float(mean + margin)}))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py CSV_PATH")
    main(sys.argv[1])
