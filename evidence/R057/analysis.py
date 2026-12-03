#!/usr/bin/env python3
"""Plant-weighted B minus A contrast and Welch confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    np.random.seed(20250308)  # Fixed for reproducibility; analysis is deterministic.
    d = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if not set(required).issubset(d.columns) or d[required].isna().any().any():
        raise ValueError("Required columns must exist and contain no missing values.")
    d['outcome'] = pd.to_numeric(d['outcome'], errors='raise')
    if not np.isfinite(d['outcome'].to_numpy()).all():
        raise ValueError("Outcomes must be finite.")
    if set(d['condition'].unique()) != {'A', 'B'}:
        raise ValueError("Expected conditions A and B only.")
    if (d.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("Each plant must occur in exactly one condition.")
    plants = d.groupby(['condition', 'unit'], as_index=False).agg(
        mean=('outcome', 'mean'), readings=('outcome', 'size'))
    a = plants.loc[plants.condition == 'A', 'mean'].to_numpy()
    b = plants.loc[plants.condition == 'B', 'mean'].to_numpy()
    if min(len(a), len(b)) < 3:
        raise ValueError("At least three plants per group required for diagnostics.")
    estimate = float(b.mean() - a.mean())
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Both group variances are zero; Welch interval undefined.")
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    margin = stats.t.ppf(0.975, df) * se
    print("Experimental unit: plant; independent randomized assignment to A or B.")
    print("Technical readings within a plant are dependent; each plant mean receives equal weight.")
    print("Target: difference B minus A in mean plant outcome (fluorescence units).")
    print("Welch t interval uses independent plant means, permits unequal variances, and relies on approximate normality of the mean difference.")
    for label, x in [('A', a), ('B', b)]:
        counts = plants.loc[plants.condition == label, 'readings']
        print(f"{label}: plants={len(x)}, mean={x.mean():.6g}, sd={x.std(ddof=1):.6g}, "
              f"range=[{x.min():.6g},{x.max():.6g}], readings/plant={counts.min()}-{counts.max()}, "
              f"Shapiro-Wilk p={stats.shapiro(x).pvalue:.6g}")
    print("Independence and logistics unrelated to outcomes are design assumptions, not testable from these data.")
    print(f"Welch degrees of freedom: {df:.6g}")
    print(json.dumps({'estimate': estimate, 'lower': float(estimate-margin),
                      'upper': float(estimate+margin)}, allow_nan=False))

if __name__ == '__main__':
    main(sys.argv[1])
