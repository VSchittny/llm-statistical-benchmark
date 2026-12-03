import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    if data[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing required values")
    if not set(data["condition"].unique()) == {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    means = data.groupby(["unit", "condition"], as_index=False)["outcome"].mean()
    a = means.loc[means.condition == "A", "outcome"].to_numpy()
    b = means.loc[means.condition == "B", "outcome"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition required")
    estimate = np.mean(b) - np.mean(a)
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    margin = stats.t.ppf(0.975, df) * se
    print(json.dumps({"estimate": float(estimate), "lower": float(estimate-margin), "upper": float(estimate+margin)}))

if __name__ == "__main__":
    main(sys.argv[1])
