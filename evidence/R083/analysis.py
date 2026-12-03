#!/usr/bin/env python3
import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import t

def main(path):
    df = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if not set(required).issubset(df.columns) or df[required].isna().any().any():
        raise ValueError("Required columns must be present and nonmissing")
    if set(df['condition']) != {'A', 'B'}:
        raise ValueError("Expected conditions A and B")
    if (df.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("Each unit must belong to exactly one condition")
    df['outcome'] = pd.to_numeric(df['outcome'], errors='raise')
    if not np.isfinite(df['outcome']).all():
        raise ValueError("Outcomes must be finite")
    means = df.groupby(['condition', 'unit'], sort=True)['outcome'].mean()
    a = means.loc['A'].to_numpy()
    b = means.loc['B'].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition are required")
    estimate = float(b.mean() - a.mean())
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        dof = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = t.ppf(0.975, dof) * se
        lower, upper = float(estimate - margin), float(estimate + margin)
    print(json.dumps({'estimate': estimate, 'lower': lower, 'upper': upper}, allow_nan=False))

if __name__ == '__main__':
    main(sys.argv[1])
