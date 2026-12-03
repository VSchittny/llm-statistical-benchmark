import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if data[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if not set(data["condition"]).issubset({"A", "B"}):
        raise ValueError("Conditions must be A or B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    plant = data.groupby(["condition", "unit"], as_index=False)["outcome"].mean()
    a = plant.loc[plant.condition == "A", "outcome"].to_numpy(dtype=float)
    b = plant.loc[plant.condition == "B", "outcome"].to_numpy(dtype=float)
    if len(a) < 2 or len(b) < 2:
        raise ValueError("At least two plants per condition are required")
    estimate = float(b.mean() - a.mean())
    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    margin = t.ppf(0.975, df) * se
    print(json.dumps({"estimate": estimate, "lower": float(estimate-margin),
                      "upper": float(estimate+margin)}))

if __name__ == "__main__":
    main(sys.argv[1])
