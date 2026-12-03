#!/usr/bin/env python3
"""Estimate the mean paired difference B - A and its two-sided t interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    df = pd.read_csv(path)
    required = ['unit', 'condition', 'outcome']
    if not set(required).issubset(df.columns):
        raise ValueError("CSV must contain unit, condition, and outcome")
    if df[required].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(df['condition'].unique()) != {'A', 'B'}:
        raise ValueError("Expected exactly conditions A and B")
    df['outcome'] = pd.to_numeric(df['outcome'], errors='raise')
    if not np.isfinite(df['outcome'].to_numpy()).all():
        raise ValueError("Outcome values must be finite")
    if df.duplicated(['unit', 'condition']).any():
        raise ValueError("Repeated unit-condition measurement")
    pairs = df.pivot(index='unit', columns='condition', values='outcome')
    if pairs[['A', 'B']].isna().any().any():
        raise ValueError("Incomplete specimen pairs")
    d = (pairs['B'] - pairs['A']).to_numpy()
    n = len(d)
    if n < 2:
        raise ValueError("At least two paired specimens required")
    mean = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    q1, q3 = np.percentile(d, [25, 75])
    iqr = q3 - q1
    outliers = int(np.count_nonzero((d < q1 - 1.5*iqr) | (d > q3 + 1.5*iqr)))
    print(f"Complete pairs: {n}; difference SD: {sd:.6g}; IQR-rule outliers: {outliers}")
    if 3 <= n <= 5000:
        sh = stats.shapiro(d)
        print(f"Shapiro-Wilk on paired differences: W={sh.statistic:.6g}, p={sh.pvalue:.6g}")
    print("Assumption: specimens are independent; within-specimen measurements are paired.")
    margin = float(stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n))
    print(json.dumps({'estimate': mean, 'lower': mean - margin, 'upper': mean + margin}, allow_nan=False))

if __name__ == '__main__':
    main(sys.argv[1])
