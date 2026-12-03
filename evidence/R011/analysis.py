import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

def main():
    df = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not df["condition"].isin(["A", "B"]).all():
        raise ValueError("Conditions must be A or B")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate unit-condition measurements")
    paired = df.pivot(index="unit", columns="condition", values="outcome")
    if set(paired.columns) != {"A", "B"} or paired.isna().any().any():
        raise ValueError("Each unit must have one measurement under each condition")
    differences = paired["B"].to_numpy(dtype=float) - paired["A"].to_numpy(dtype=float)
    if len(differences) < 2 or not np.isfinite(differences).all():
        raise ValueError("At least two finite paired differences are required")
    estimate = float(np.mean(differences))
    margin = float(stats.t.ppf(0.975, len(differences) - 1) * stats.sem(differences))
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}))

if __name__ == "__main__":
    main()
