#!/usr/bin/env python3
"""Estimate the equally plant-weighted B-minus-A contrast with a Welch interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    needed = ['unit', 'condition', 'outcome']
    if not set(needed).issubset(data.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if data[needed].isna().any().any():
        raise ValueError("Missing plant, condition, or outcome")
    data['outcome'] = pd.to_numeric(data['outcome'], errors='raise')
    if not np.isfinite(data['outcome']).all():
        raise ValueError("Outcome must be finite")
    if set(data['condition']) != {'A', 'B'}:
        raise ValueError("Expected exactly conditions A and B")
    if (data.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("A plant appears in multiple conditions")
    plants = data.groupby(['unit', 'condition'], as_index=False).agg(
        plant_mean=('outcome', 'mean'), readings=('outcome', 'size'))
    a = plants.loc[plants.condition == 'A', 'plant_mean'].to_numpy()
    b = plants.loc[plants.condition == 'B', 'plant_mean'].to_numpy()
    if len(a) < 3 or len(b) < 3:
        raise ValueError("Need at least three plants per group")
    va, vb = a.var(ddof=1), b.var(ddof=1)
    se2 = va / len(a) + vb / len(b)
    if se2 <= 0:
        raise ValueError("Welch interval undefined for zero standard error")
    dof = se2**2 / ((va / len(a))**2 / (len(a)-1) +
                    (vb / len(b))**2 / (len(b)-1))
    estimate = float(b.mean() - a.mean())
    half = float(stats.t.ppf(0.975, dof) * np.sqrt(se2))
    for name, x in [('A', a), ('B', b)]:
        counts = plants.loc[plants.condition == name, 'readings']
        print(f"{name}: plants={len(x)}, readings/plant={counts.min()}..{counts.max()}, "
              f"mean={x.mean():.6g}, sd={x.std(ddof=1):.6g}, "
              f"range={x.min():.6g}..{x.max():.6g}, "
              f"Shapiro-Wilk p={stats.shapiro(x).pvalue:.6g}")
    print(f"Welch df={dof:.6g}; plant-level observations assumed independent by randomization.")
    print(json.dumps({'estimate': estimate, 'lower': estimate-half, 'upper': estimate+half},
                     allow_nan=False))

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py path/to/data.csv")
    main(sys.argv[1])
