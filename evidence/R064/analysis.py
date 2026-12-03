import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

data = pd.read_csv(sys.argv[1])
if data[["unit", "condition", "outcome"]].isna().any().any():
    raise ValueError("Missing values in required columns")
if set(data["condition"]) != {"A", "B"}:
    raise ValueError("Expected conditions A and B")
if (data.groupby("unit")["condition"].nunique() != 1).any():
    raise ValueError("A plant occurs in more than one condition")
plants = data.groupby(["unit", "condition"], as_index=False)["outcome"].mean()
a = plants.loc[plants.condition == "A", "outcome"].to_numpy()
b = plants.loc[plants.condition == "B", "outcome"].to_numpy()
if min(len(a), len(b)) < 2:
    raise ValueError("At least two plants per group are required")
estimate = float(np.mean(b) - np.mean(a))
va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
se = np.sqrt(va + vb)
df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
margin = float(t.ppf(0.975, df) * se)
print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}))
