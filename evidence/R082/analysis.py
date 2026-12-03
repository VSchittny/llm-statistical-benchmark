#!/usr/bin/env python3
"""Equal-plant-weight B minus A comparison; run: python analysis.py DATA.csv."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if any(c not in df for c in required) or df[required].isna().any().any():
        raise ValueError("Required columns must exist and contain no missing values.")
    df['outcome'] = pd.to_numeric(df['outcome'], errors='raise')
    if not np.isfinite(df['outcome']).all():
        raise ValueError("Outcomes must be finite.")
    if set(df['condition']) != {'A', 'B'}:
        raise ValueError("Conditions must be A and B.")
    if (df.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("Each plant must belong to exactly one condition.")
    plants = df.groupby(['condition', 'unit'], sort=True)['outcome'].mean()
    a = plants.loc['A'].to_numpy()
    b = plants.loc['B'].to_numpy()
    if min(len(a), len(b)) < 3:
        raise ValueError("At least three plants per condition are required.")
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    se2 = va / len(a) + vb / len(b)
    if se2 <= 0:
        raise ValueError("Welch interval requires positive standard error.")
    dfree = se2**2 / ((va / len(a))**2 / (len(a)-1) + (vb / len(b))**2 / (len(b)-1))
    estimate = np.mean(b) - np.mean(a)
    margin = stats.t.ppf(.975, dfree) * np.sqrt(se2)
    print("Experimental unit: plant; randomly assigned A or B; readings within plants are dependent.")
    print("Target: difference B minus A in equally weighted mean plant outcomes.")
    print("Checks: no missing or nonfinite values; each plant has one condition.")
    for name, x in [('A', a), ('B', b)]:
        shapiro = stats.shapiro(x) if len(x) <= 5000 else None
        print(f"{name}: plants={len(x)}, mean={np.mean(x):.6g}, SD={np.std(x, ddof=1):.6g}, "
              f"range=({np.min(x):.6g}, {np.max(x):.6g}), "
              f"Shapiro p={shapiro.pvalue:.6g}" if shapiro else
              f"{name}: plants={len(x)}, mean={np.mean(x):.6g}, SD={np.std(x, ddof=1):.6g}")
    print(f"Welch unequal-variance t interval; df={dfree:.6g}. Independence follows from plant randomization; normality is approximate.")
    print(json.dumps({'estimate': float(estimate), 'lower': float(estimate-margin), 'upper': float(estimate+margin)}))

if __name__ == '__main__':
    main(sys.argv[1])
