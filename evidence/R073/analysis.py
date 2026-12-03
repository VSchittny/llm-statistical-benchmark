import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import t

def main():
    data = pd.read_csv(sys.argv[1])
    if data[["unit", "condition", "outcome"]].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(data["condition"]) != {"A", "B"}:
        raise ValueError("Expected only conditions A and B")
    if data.duplicated(["unit", "condition"]).any():
        raise ValueError("Each unit must have one measurement per condition")
    wide = data.pivot(index="unit", columns="condition", values="outcome")
    if wide[["A", "B"]].isna().any().any():
        raise ValueError("Each unit must have both A and B")
    differences = (wide["B"] - wide["A"]).to_numpy(dtype=float)
    if len(differences) < 2 or not np.isfinite(differences).all():
        raise ValueError("At least two finite paired differences are required")
    estimate = float(np.mean(differences))
    se = float(np.std(differences, ddof=1) / np.sqrt(len(differences)))
    margin = float(t.ppf(0.975, len(differences) - 1) * se)
    print(json.dumps({"estimate": estimate, "lower": estimate - margin, "upper": estimate + margin}))

if __name__ == "__main__":
    main()
