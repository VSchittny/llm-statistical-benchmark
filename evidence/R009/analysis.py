import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main():
    data = pd.read_csv(sys.argv[1])
    if data[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if not data["condition"].isin(["A", "B"]).all():
        raise ValueError("Unexpected condition")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A unit occurs in multiple conditions")
    means = data.groupby(["condition", "unit"], as_index=False)["outcome"].mean()
    a = means.loc[means.condition == "A", "outcome"].to_numpy(dtype=float)
    b = means.loc[means.condition == "B", "outcome"].to_numpy(dtype=float)
    if len(a) < 2 or len(b) < 2 or not np.isfinite(np.r_[a, b]).all():
        raise ValueError("Need at least two finite plant means per condition")
    estimate = np.mean(b) - np.mean(a)
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = t.ppf(0.975, df) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({"estimate": float(estimate), "lower": float(lower), "upper": float(upper)}, allow_nan=False))

if __name__ == "__main__":
    main()
