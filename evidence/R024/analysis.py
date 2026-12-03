#!/usr/bin/env python3
"""Paired mean change and two-sided 95% Student t confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    if not {'unit', 'condition', 'outcome'}.issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, outcome")
    if df[['unit', 'condition', 'outcome']].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(df['condition']) != {'A', 'B'}:
        raise ValueError("Conditions must be A and B")
    df['outcome'] = pd.to_numeric(df['outcome'], errors='raise')
    if not np.isfinite(df['outcome']).all():
        raise ValueError("Outcome values must be finite")
    if df.duplicated(['unit', 'condition']).any():
        raise ValueError("Repeated unit-condition measurements")
    wide = df.pivot(index='unit', columns='condition', values='outcome')
    if wide.isna().any().any():
        raise ValueError("Incomplete specimen pairs")
    d = (wide['B'] - wide['A']).to_numpy(dtype=float)
    n = len(d)
    if n < 3:
        raise ValueError("At least three paired specimens required")
    mean = float(np.mean(d))
    se = float(stats.sem(d))
    lo, hi = stats.t.interval(0.95, n - 1, loc=mean, scale=se) if se > 0 else (mean, mean)
    q1, q3 = np.percentile(d, [25, 75])
    iqr = q3 - q1
    outliers = int(np.sum((d < q1 - 1.5 * iqr) | (d > q3 + 1.5 * iqr)))
    print(f"n={n}; Shapiro-Wilk p={stats.shapiro(d).pvalue:.6g}; "
          f"1.5-IQR outliers={outliers}; independent specimens and randomized "
          "order/no carryover are design assumptions, not verifiable here.",
          file=sys.stderr)
    print(json.dumps({'estimate': mean, 'lower': float(lo), 'upper': float(hi)}))

if __name__ == '__main__':
    main(sys.argv[1])
