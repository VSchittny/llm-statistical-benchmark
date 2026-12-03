#!/usr/bin/env python3
import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    print("Plan: plant is the experimental unit; A/B were randomized independently at plant level. Technical readings within a plant are dependent. Target: difference B minus A in equally weighted plant means.")
    print("Use Welch's two-sample t interval on plant means: it accommodates unequal between-plant variance and avoids treating technical readings as replicates. Independence between plants follows from the design; the t interval is approximate and relies on reasonably well-behaved plant means.")
    df = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if not all(k in df for k in required):
        raise ValueError("Required columns missing")
    if df[required].isna().any().any():
        raise ValueError("Missing plant ID, condition, or outcome")
    df['outcome'] = pd.to_numeric(df['outcome'], errors='raise')
    if not np.isfinite(df['outcome']).all():
        raise ValueError("Nonfinite outcomes")
    if set(df.condition.unique()) != {'A', 'B'}:
        raise ValueError("Expected exactly conditions A and B")
    if (df.groupby('unit').condition.nunique() != 1).any():
        raise ValueError("Plant assigned to multiple conditions")
    plant = df.groupby(['condition', 'unit'], sort=True).outcome.agg(['mean', 'size'])
    a = plant.loc['A']['mean'].to_numpy()
    b = plant.loc['B']['mean'].to_numpy()
    if min(len(a), len(b)) < 3:
        raise ValueError("Need at least three plants per group")
    for name, x in [('A', a), ('B', b)]:
        print(f"{name}: plants={len(x)}, mean={np.mean(x):.6f}, SD={np.std(x, ddof=1):.6f}, Shapiro-Wilk p={stats.shapiro(x).pvalue:.6g}")
    print(f"Technical readings per plant: min={plant['size'].min()}, max={plant['size'].max()}; no missing values or cross-condition plant IDs.")
    print("Normality diagnostics are not proof; randomization, independence and outcome-independent reading counts are design assumptions, not verifiable from this file.")
    va = np.var(a, ddof=1) / len(a)
    vb = np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Zero estimated standard error")
    df_w = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    estimate = float(np.mean(b) - np.mean(a))
    margin = float(stats.t.ppf(0.975, df_w) * se)
    print(f"Welch degrees of freedom={df_w:.6f}, standard error={se:.6f}")
    print(json.dumps({'estimate': estimate, 'lower': estimate-margin, 'upper': estimate+margin}))

if __name__ == '__main__':
    main(sys.argv[1])
