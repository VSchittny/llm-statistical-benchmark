import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    df = pd.read_csv(sys.argv[1])
    if not {"unit", "condition", "outcome"}.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing values are not supported")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected only conditions A and B")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate unit-condition measurements")
    wide = df.pivot(index="unit", columns="condition", values="outcome")
    if wide[["A", "B"]].isna().any().any():
        raise ValueError("Each unit must have both conditions")
    d = wide["B"].to_numpy(dtype=float) - wide["A"].to_numpy(dtype=float)
    if len(d) < 2 or not np.isfinite(d).all():
        raise ValueError("At least two finite paired differences required")
    estimate = float(np.mean(d))
    se = float(stats.sem(d))
    margin = float(stats.t.ppf(0.975, len(d)-1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate-margin, "upper": estimate+margin}))

if __name__ == "__main__":
    main()
