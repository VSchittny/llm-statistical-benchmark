import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main(path):
    df = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(df.columns) or df[required].isna().any().any():
        raise ValueError("Missing required columns or values")
    if not set(df["condition"].unique()) == {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    plant = df.groupby(["condition", "unit"], as_index=False)["outcome"].mean()
    a = plant.loc[plant.condition == "A", "outcome"].to_numpy()
    b = plant.loc[plant.condition == "B", "outcome"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per group are required")
    estimate = float(b.mean() - a.mean())
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df_w = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = t.ppf(0.975, df_w) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({"estimate": estimate, "lower": float(lower), "upper": float(upper)}))

if __name__ == "__main__":
    main(sys.argv[1])
