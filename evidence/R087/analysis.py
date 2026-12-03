#!/usr/bin/env python3
"""Paired specimen analysis. Usage: python analysis.py INPUT.csv."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if any(c not in df for c in required):
        raise ValueError("CSV must contain unit, condition and outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing unit, condition or outcome")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be A and B")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate specimen-condition observations")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide.isna().any().any() or len(wide) < 2:
        raise ValueError("Each specimen must have both conditions; at least two pairs needed")
    d = (wide["B"] - wide["A"]).to_numpy()
    n = len(d)
    estimate = float(np.mean(d))
    se = float(np.std(d, ddof=1) / np.sqrt(n))
    critical = float(stats.t.ppf(0.975, n-1))
    lower, upper = estimate-critical*se, estimate+critical*se
    q1, q3 = np.percentile(d, [25, 75])
    iqr = q3-q1
    outliers = int(np.sum((d < q1-1.5*iqr) | (d > q3+1.5*iqr)))
    print("Pairs: {}; difference SD: {:.6g}; IQR-rule outliers: {}".format(n, np.std(d, ddof=1), outliers))
    if 3 <= n <= 5000:
        sh = stats.shapiro(d)
        print("Shapiro-Wilk differences: W={:.6g}, p={:.6g}".format(sh.statistic, sh.pvalue))
    print("Assumptions: independent specimens, randomized order and no carryover per design; approximate normality of paired differences for the t interval.")
    print(json.dumps({"estimate": estimate, "lower": lower, "upper": upper}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py INPUT.csv")
    main(sys.argv[1])
