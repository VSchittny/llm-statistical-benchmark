import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

def main():
    data = pd.read_csv(sys.argv[1])
    required = ["unit", "condition", "outcome"]
    if data[required].isna().any().any():
        raise ValueError("Missing required values")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Conditions must be A and B")
    if data.duplicated(["unit", "condition"]).any():
        raise ValueError("Duplicate specimen-condition measurements")
    pairs = data.pivot(index="unit", columns="condition", values="outcome")
    if pairs[["A", "B"]].isna().any().any():
        raise ValueError("Each specimen must have both measurements")
    diff = pairs["B"].to_numpy(dtype=float) - pairs["A"].to_numpy(dtype=float)
    if len(diff) < 2 or not np.isfinite(diff).all():
        raise ValueError("At least two finite paired differences are required")
    estimate = float(np.mean(diff))
    se = stats.sem(diff)
    margin = float(stats.t.ppf(0.975, len(diff) - 1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}, allow_nan=False))

if __name__ == "__main__":
    main()
