#!/usr/bin/env python3
"""Plant-weighted B minus A contrast with a Welch t confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = {"unit", "condition", "outcome"}
    if not required.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition and outcome")
    if df[list(required)].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant appears in more than one condition")

    plants = df.groupby(["unit", "condition"], as_index=False).agg(
        outcome=("outcome", "mean"), readings=("outcome", "size"))
    groups = {c: plants.loc[plants["condition"] == c, "outcome"].to_numpy()
              for c in ("A", "B")}
    a, b = groups["A"], groups["B"]
    if min(len(a), len(b)) < 2:
        raise ValueError("Need at least two plants per condition")
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    xa, xb = va / len(a), vb / len(b)
    se = np.sqrt(xa + xb)
    if se == 0:
        raise ValueError("Both plant-level sample variances are zero")
    df_w = (xa + xb) ** 2 / (xa ** 2 / (len(a) - 1) + xb ** 2 / (len(b) - 1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df_w) * se)
    print("Unit: plant; treatment randomized between plants; readings within plant are dependent.")
    print("Target: difference B minus A in equally weighted mean plant outcomes.")
    for c in ("A", "B"):
        x = groups[c]
        counts = plants.loc[plants["condition"] == c, "readings"]
        shapiro = stats.shapiro(x).pvalue if 3 <= len(x) <= 5000 else float("nan")
        print(f"{c}: plants={len(x)}, readings per plant={counts.min()}-{counts.max()}, "
              f"mean={np.mean(x):.6g}, SD={np.std(x, ddof=1):.6g}, "
              f"range={np.min(x):.6g}-{np.max(x):.6g}, Shapiro p={shapiro:.4g}")
    print("Independent plants assumed from randomization; Welch interval allows unequal variances.")
    print(f"Welch degrees of freedom={df_w:.6g}; standard error={se:.6g}")
    print(json.dumps({"estimate": estimate, "lower": estimate - margin,
                      "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py path/to/data.csv")
    main(sys.argv[1])
