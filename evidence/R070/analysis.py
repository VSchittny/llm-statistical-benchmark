import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ["unit", "condition", "outcome"]
    if not set(required).issubset(df.columns):
        raise ValueError("CSV must contain unit, condition and outcome columns")
    if df[required].isna().any().any():
        raise ValueError("Missing values in required columns")
    if set(df["condition"]) != {"A", "B"}:
        raise ValueError("Expected conditions A and B only")
    df["outcome"] = pd.to_numeric(df["outcome"], errors="raise")
    if not np.isfinite(df["outcome"].to_numpy()).all():
        raise ValueError("Outcomes must be finite")
    if df.duplicated(["unit", "condition"]).any():
        raise ValueError("Each unit must have one measurement per condition")
    paired = df.pivot(index="unit", columns="condition", values="outcome")
    if paired[["A", "B"]].isna().any().any() or len(paired) < 2:
        raise ValueError("At least two complete pairs are required")
    d = (paired["B"] - paired["A"]).to_numpy()
    estimate = float(np.mean(d))
    margin = float(stats.t.ppf(0.975, len(d)-1) * stats.sem(d))
    print(json.dumps({"estimate": estimate, "lower": estimate-margin, "upper": estimate+margin}))

if __name__ == "__main__":
    main(sys.argv[1])
