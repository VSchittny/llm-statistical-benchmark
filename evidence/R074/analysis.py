#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    df = pd.read_csv(sys.argv[1])
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing values are not permitted")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B only")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate unit-condition observations")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide[["A", "B"]].isna().any().any() or len(wide) < 2:
        raise ValueError("At least two complete pairs are required")
    diff = wide["B"].to_numpy(dtype=float) - wide["A"].to_numpy(dtype=float)
    if not np.isfinite(diff).all():
        raise ValueError("Outcomes must be finite")
    estimate = float(np.mean(diff))
    margin = float(stats.t.ppf(0.975, len(diff) - 1) * stats.sem(diff))
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}))

if __name__ == "__main__":
    main()
