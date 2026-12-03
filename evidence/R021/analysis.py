#!/usr/bin/env python3
"""Plant-weighted B minus A difference and Welch 95% confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if any(c not in df.columns for c in required) or df[required].isna().any().any():
        raise ValueError("Required columns must be present and nonmissing")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected exactly conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant occurs in more than one condition")
    means = df.groupby(["condition", "unit"], sort=True)["outcome"].mean()
    a = means.loc["A"].to_numpy()
    b = means.loc["B"].to_numpy()
    if min(len(a), len(b)) < 3:
        raise ValueError("At least three plants per group are required")
    for label, x in (("A", a), ("B", b)):
        shapiro = stats.shapiro(x)
        print(f"{label}: n={len(x)}, mean={np.mean(x)}, SD={np.std(x, ddof=1)}, "
              f"Shapiro-Wilk p={shapiro.pvalue}", file=sys.stderr)
    counts = df.groupby(["condition", "unit"]).size()
    print(f"Technical readings per plant: {counts.min()} to {counts.max()}",
          file=sys.stderr)
    estimate = float(np.mean(b) - np.mean(a))
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        dof = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = stats.t.ppf(0.975, dof) * se
        lower, upper = float(estimate-margin), float(estimate+margin)
    print(json.dumps({"estimate": estimate, "lower": lower, "upper": upper},
                     allow_nan=False))

if __name__ == "__main__":
    main(sys.argv[1])
