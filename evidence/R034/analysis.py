#!/usr/bin/env python3
"""Equal-plant-weight difference in means and Welch confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if not set(required).issubset(df.columns) or df[required].isna().any().any():
        raise ValueError("Required columns must exist and contain no missing values.")
    df['outcome'] = pd.to_numeric(df['outcome'], errors='raise')
    if not np.isfinite(df['outcome']).all():
        raise ValueError("Outcomes must be finite.")
    if set(df['condition']) != {'A', 'B'}:
        raise ValueError("Expected exactly conditions A and B.")
    if (df.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition.")
    plants = df.groupby(['condition', 'unit'], as_index=False).agg(
        outcome=('outcome', 'mean'), readings=('outcome', 'size'))
    a = plants.loc[plants.condition == 'A', 'outcome'].to_numpy()
    b = plants.loc[plants.condition == 'B', 'outcome'].to_numpy()
    if min(len(a), len(b)) < 3:
        raise ValueError("At least three plants per group are required.")
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    xa, xb = va / len(a), vb / len(b)
    se = np.sqrt(xa + xb)
    if se == 0:
        raise ValueError("Both plant-level sample variances are zero.")
    df_w = (xa + xb)**2 / (xa**2 / (len(a)-1) + xb**2 / (len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df_w) * se)
    for label, x in [('A', a), ('B', b)]:
        print(f"{label}: plants={len(x)}, mean={np.mean(x):.6g}, "
              f"SD={np.std(x, ddof=1):.6g}, Shapiro-Wilk p={stats.shapiro(x).pvalue:.6g}")
    print("Technical readings per plant:", plants.readings.value_counts().sort_index().to_dict())
    print(f"Welch degrees of freedom: {df_w:.6g}")
    print(json.dumps({'estimate': estimate, 'lower': estimate-margin, 'upper': estimate+margin}))

if __name__ == '__main__':
    main(sys.argv[1])
