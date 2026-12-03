import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    df = pd.read_csv(sys.argv[1])
    if df[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not df["condition"].isin(["A", "B"]).all():
        raise ValueError("Expected conditions A and B only")
    if (df.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each unit must belong to one condition")
    plants = df.groupby(["condition", "unit"], as_index=False)["outcome"].mean()
    a = plants.loc[plants.condition == "A", "outcome"].to_numpy(dtype=float)
    b = plants.loc[plants.condition == "B", "outcome"].to_numpy(dtype=float)
    if len(a) < 2 or len(b) < 2 or not np.isfinite(np.r_[a, b]).all():
        raise ValueError("At least two finite plant means per group are required")
    estimate = b.mean() - a.mean()
    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df_welch = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = stats.t.ppf(0.975, df_welch) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({"estimate": float(estimate), "lower": float(lower), "upper": float(upper)}))

if __name__ == "__main__":
    main()
