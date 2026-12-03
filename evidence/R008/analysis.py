#!/usr/bin/env python3
"""Equal-plant-weight B minus A and Welch 95% confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if not set(required).issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    df['outcome'] = pd.to_numeric(df['outcome'], errors='raise')
    if not np.isfinite(df['outcome']).all():
        raise ValueError("Nonfinite outcome")
    if set(df['condition']) != {'A', 'B'}:
        raise ValueError("Expected conditions A and B")
    if (df.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("Each plant must belong to exactly one condition")
    plants = df.groupby(['condition', 'unit'], sort=True)['outcome'].agg(['mean', 'size'])
    a = plants.loc['A', 'mean'].to_numpy()
    b = plants.loc['B', 'mean'].to_numpy()
    if len(a) < 2 or len(b) < 2:
        raise ValueError("Need at least two plants per arm")
    estimate = float(b.mean() - a.mean())
    va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    se2 = va + vb
    if se2 == 0:
        raise ValueError("Both sample variances are zero")
    dfw = se2**2 / (va**2/(len(a)-1) + vb**2/(len(b)-1))
    margin = stats.t.ppf(.975, dfw) * np.sqrt(se2)
    print("Plants A/B:", len(a), len(b), "; readings per plant:",
          int(plants['size'].min()), "to", int(plants['size'].max()))
    print("Plant-mean SD A/B:", a.std(ddof=1), b.std(ddof=1))
    if len(a) >= 3 and len(b) >= 3:
        print("Shapiro-Wilk p A/B:", stats.shapiro(a).pvalue, stats.shapiro(b).pvalue)
    print("Welch degrees of freedom:", dfw)
    print(json.dumps({'estimate': estimate, 'lower': float(estimate-margin),
                      'upper': float(estimate+margin)}))

if __name__ == '__main__':
    main(sys.argv[1])
