import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import t

def main():
    df = pd.read_csv(sys.argv[1])
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing required data")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    means = df.groupby(["condition", "unit"])["outcome"].mean()
    a = means.loc["A"].to_numpy(dtype=float)
    b = means.loc["B"].to_numpy(dtype=float)
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition required")
    estimate = float(b.mean() - a.mean())
    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    df_w = (va + vb)**2 / (va**2 / (len(a) - 1) + vb**2 / (len(b) - 1))
    margin = t.ppf(0.975, df_w) * se
    print(json.dumps({"estimate": estimate, "lower": float(estimate - margin), "upper": float(estimate + margin)}))

if __name__ == "__main__":
    main()
