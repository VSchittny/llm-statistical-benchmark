#!/usr/bin/env python3
"""Equal-plant-weight B-A difference and Welch 95% confidence interval."""
import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    d = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if not set(required).issubset(d.columns) or d[required].isna().any().any():
        raise ValueError("Required columns must exist and contain no missing values")
    d['outcome'] = pd.to_numeric(d['outcome'], errors='raise')
    if not np.isfinite(d['outcome']).all():
        raise ValueError("Outcomes must be finite")
    if set(d['condition']) != {'A', 'B'}:
        raise ValueError("Expected conditions A and B")
    if (d.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    plant = d.groupby(['condition', 'unit'], sort=True)['outcome'].mean()
    a = plant.loc['A'].to_numpy()
    b = plant.loc['B'].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per group are required")
    estimate = float(b.mean() - a.mean())
    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df = (va + vb)**2 / (va**2/(len(a)-1) + vb**2/(len(b)-1))
        margin = stats.t.ppf(0.975, df) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({'estimate': estimate, 'lower': float(lower), 'upper': float(upper)}))

if __name__ == '__main__':
    main(sys.argv[1])
