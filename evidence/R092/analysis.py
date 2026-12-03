#!/usr/bin/env python3
"""Plant-weighted B minus A difference and Welch 95% confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if any(c not in data.columns for c in required):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if data[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    data['outcome'] = pd.to_numeric(data['outcome'], errors='raise')
    if not np.isfinite(data['outcome']).all():
        raise ValueError("Outcomes must be finite")
    if set(data['condition']) != {'A', 'B'}:
        raise ValueError("Expected exactly conditions A and B")
    if (data.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("A unit appears in multiple conditions")

    # Plant is the experimental unit; technical readings are dependent.
    # Equal-precision readings are averaged within each plant, so each plant
    # contributes exactly once regardless of its number of readings.
    plant = data.groupby(['condition', 'unit'], sort=True)['outcome'].mean()
    a = plant.loc['A'].to_numpy()
    b = plant.loc['B'].to_numpy()
    if min(len(a), len(b)) < 3:
        raise ValueError("At least three plants per group are needed")
    # Random allocation supports independent plant observations; Welch's method
    # permits unequal variances. Shapiro-Wilk is diagnostic, not proof of
    # normality. Treatment effects are differences in means, not readings.
    for name, x in [('A', a), ('B', b)]:
        print(f"{name}: plants={len(x)}, mean={np.mean(x):.8g}, "
              f"sd={np.std(x, ddof=1):.8g}, Shapiro p={stats.shapiro(x).pvalue:.5g}",
              file=sys.stderr)
    estimate = float(np.mean(b) - np.mean(a))
    va = np.var(a, ddof=1) / len(a)
    vb = np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Both groups have zero observed variance")
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    margin = stats.t.ppf(0.975, df) * se
    print(json.dumps({'estimate': estimate, 'lower': float(estimate-margin),
                      'upper': float(estimate+margin)}, allow_nan=False))

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python analysis.py CSV_PATH")
    main(sys.argv[1])
