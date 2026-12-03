#!/usr/bin/env python3
"""Plant-randomized experiment: equal-weight plant means, B minus A.

Plan: plants are the experimental units and were individually randomized; technical
readings within a plant are dependent. The estimand is the difference in mean
plant outcome. Average readings within each plant, then use an independent-sample
Welch t interval, allowing different plant-level variances. Random assignment
supports independence between plants; it cannot be verified from the CSV.
The stated equal reading precision and outcome-independent reading counts
justify unweighted plant averages. Validate data and examine group size,
plant-level normality, outliers and variance; t inference is approximate,
especially if there are severe outliers or non-normality in small samples.
"""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if any(c not in df.columns for c in required):
        raise ValueError('Missing required columns')
    if df[required].isna().any().any():
        raise ValueError('Missing values in required columns')
    df['outcome'] = pd.to_numeric(df['outcome'], errors='raise')
    if not np.isfinite(df['outcome']).all():
        raise ValueError('Non-finite outcomes')
    if set(df['condition'].unique()) != {'A', 'B'}:
        raise ValueError('Expected exactly conditions A and B')
    if (df.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError('A plant appears in multiple conditions')
    means = df.groupby(['condition', 'unit'], sort=True)['outcome'].mean()
    a = means.loc['A'].to_numpy()
    b = means.loc['B'].to_numpy()
    if min(len(a), len(b)) < 3:
        raise ValueError('At least three plants per condition required')
    for label, x in [('A', a), ('B', b)]:
        q1, q3 = np.percentile(x, [25, 75])
        iqr = q3 - q1
        outliers = int(((x < q1 - 1.5 * iqr) | (x > q3 + 1.5 * iqr)).sum())
        print(f'{label}: n={len(x)}, mean={np.mean(x):.6g}, '
              f'sd={np.std(x, ddof=1):.6g}, Shapiro p={stats.shapiro(x).pvalue:.6g}, '
              f'IQR outliers={outliers}', file=sys.stderr)
    print('Independence and measurement-logistics assumptions rely on design, not tests.',
          file=sys.stderr)
    va, vb = np.var(a, ddof=1)/len(a), np.var(b, ddof=1)/len(b)
    se = np.sqrt(va + vb)
    dfree = (va + vb)**2 / (va**2/(len(a)-1) + vb**2/(len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, dfree) * se)
    print(json.dumps({'estimate': estimate, 'lower': estimate-margin,
                      'upper': estimate+margin}, allow_nan=False))

if __name__ == '__main__':
    main(sys.argv[1])
