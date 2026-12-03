#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

def main():
    df = pd.read_csv(sys.argv[1])
    if df[['unit', 'condition', 'outcome']].isna().any().any():
        raise ValueError("Missing values in required columns")
    if set(df['condition'].unique()) != {'A', 'B'}:
        raise ValueError("Expected conditions A and B")
    if (df.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("A plant belongs to multiple conditions")
    means = df.groupby(['condition', 'unit'])['outcome'].mean()
    a = means.loc['A'].to_numpy(dtype=float)
    b = means.loc['B'].to_numpy(dtype=float)
    if len(a) < 2 or len(b) < 2 or not np.isfinite(np.r_[a, b]).all():
        raise ValueError("Need at least two finite plant means per condition")
    va = np.var(a, ddof=1) / len(a)
    vb = np.var(b, ddof=1) / len(b)
    estimate = float(np.mean(b) - np.mean(a))
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        dfree = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = t.ppf(0.975, dfree) * se
        lower, upper = float(estimate - margin), float(estimate + margin)
    print(json.dumps({'estimate': estimate, 'lower': lower, 'upper': upper}, allow_nan=False))

if __name__ == '__main__':
    main()
