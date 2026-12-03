import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if any(col not in data for col in required):
        raise ValueError("CSV must have unit, condition and outcome columns")
    if data[required].isna().any().any():
        raise ValueError("Missing unit, condition or outcome")
    data["outcome"] = pd.to_numeric(data["outcome"], errors="raise")
    if not np.isfinite(data["outcome"]).all():
        raise ValueError("Non-finite outcome")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B")
    if (data.groupby("unit")["condition"].nunique() != 1).any():
        raise ValueError("A plant appears in multiple conditions")
    plants = data.groupby(["unit", "condition"], as_index=False)["outcome"].mean()
    a = plants.loc[plants.condition == "A", "outcome"].to_numpy()
    b = plants.loc[plants.condition == "B", "outcome"].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition are required")
    for name, x in [("A", a), ("B", b)]:
        q1, q3 = np.quantile(x, [0.25, 0.75])
        outliers = np.sum((x < q1 - 1.5 * (q3-q1)) | (x > q3 + 1.5 * (q3-q1)))
        normality = stats.shapiro(x).pvalue if 3 <= len(x) <= 5000 else float("nan")
        print(f"{name}: plants={len(x)}, SD={np.std(x, ddof=1):.6g}, "
              f"IQR outliers={outliers}, Shapiro p={normality:.6g}", file=sys.stderr)
    va, vb = np.var(a, ddof=1)/len(a), np.var(b, ddof=1)/len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Both groups have zero sampling variance")
    df = (va + vb)**2 / (va**2/(len(a)-1) + vb**2/(len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate-margin, "upper": estimate+margin}))

if __name__ == "__main__":
    main(sys.argv[1])
