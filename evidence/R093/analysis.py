#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

# Randomized order and absence of carryover are given by the design;
# independent specimens are assumed and cannot be verified from the CSV.
np.random.seed(0)
df = pd.read_csv(sys.argv[1])
required = {"unit", "condition", "outcome"}
if not required.issubset(df.columns) or df[list(required)].isna().any().any():
    raise ValueError("Required fields must be present and nonmissing")
if set(df["condition"]) != {"A", "B"} or df.duplicated(["unit", "condition"]).any():
    raise ValueError("Expected exactly one measurement per unit and condition")
df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
if not np.isfinite(df["outcome"].to_numpy()).all():
    raise ValueError("Outcomes must be finite")
wide = df.pivot(index="unit", columns="condition", values="outcome")
if wide.isna().any().any() or len(wide) < 2:
    raise ValueError("At least two complete pairs are required")
d = (wide["B"] - wide["A"]).to_numpy()
n = len(d)
estimate = float(np.mean(d))
se = float(stats.sem(d))
margin = float(stats.t.ppf(0.975, n - 1) * se)
if n >= 3:
    shapiro = stats.shapiro(d)
    print(f"n={n}; difference SD={np.std(d, ddof=1):.6g}; "
          f"Shapiro-Wilk p={shapiro.pvalue:.6g}; "
          f"range=[{d.min():.6g}, {d.max():.6g}]", file=sys.stderr)
print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}))
