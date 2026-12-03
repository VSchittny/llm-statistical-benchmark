import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

np.random.seed(20250308)

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not all(c in data.columns for c in required):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing required values")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Outcomes must be finite")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant appears in multiple conditions")
    plants = data.groupby(["unit", "condition"], as_index=False)["outcome"].mean()
    a = plants.loc[plants.condition == "A", "outcome"].to_numpy()
    b = plants.loc[plants.condition == "B", "outcome"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition are required")
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    se2 = va / len(a) + vb / len(b)
    if se2 <= 0:
        raise ValueError("Cannot construct a Welch interval with zero standard error")
    df = se2**2 / ((va / len(a))**2 / (len(a)-1) + (vb / len(b))**2 / (len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df) * np.sqrt(se2))
    print("Plant counts A/B:", len(a), len(b))
    print("Plant-mean SDs A/B:", np.sqrt(va), np.sqrt(vb))
    for label, x in (("A", a), ("B", b)):
        if 3 <= len(x) <= 5000:
            print("Shapiro-Wilk", label, "p:", stats.shapiro(x).pvalue)
    print("Technical readings per plant min/max:", data.groupby("unit").size().min(), data.groupby("unit").size().max())
    print(json.dumps({"estimate": estimate, "lower": estimate-margin, "upper": estimate+margin}, allow_nan=False))

if __name__ == "__main__":
    main(sys.argv[1])
