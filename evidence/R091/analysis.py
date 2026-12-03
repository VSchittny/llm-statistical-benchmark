#!/usr/bin/env python3
"""Paired mean B-minus-A and two-sided 95% Student t confidence interval."""
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    data = pd.read_csv(path)
    if not {'unit', 'condition', 'outcome'}.issubset(data.columns):
        raise ValueError("Required columns: unit, condition, outcome")
    if data[['unit', 'condition', 'outcome']].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(data['condition']) != {'A', 'B'}:
        raise ValueError("Expected exactly conditions A and B")
    if data.duplicated(['unit', 'condition']).any():
        raise ValueError("Repeated specimen-condition combination")
    data['outcome'] = pd.to_numeric(data['outcome'], errors='raise')
    if not np.isfinite(data['outcome'].to_numpy()).all():
        raise ValueError("Nonfinite outcome")
    paired = data.pivot(index='unit', columns='condition', values='outcome')
    if paired[['A', 'B']].isna().any().any():
        raise ValueError("Incomplete specimen pair")
    d = (paired['B'] - paired['A']).to_numpy()
    n = len(d)
    if n < 3:
        raise ValueError("At least 3 paired specimens required")
    q1, q3 = np.percentile(d, [25, 75])
    outliers = np.sum((d < q1 - 1.5*(q3-q1)) | (d > q3 + 1.5*(q3-q1)))
    print(f"Complete pairs: {n}; differences SD: {np.std(d, ddof=1):.6g}; "
          f"range: [{np.min(d):.6g}, {np.max(d):.6g}]; "
          f"IQR-flagged differences: {outliers}")
    if n <= 5000:
        print(f"Shapiro-Wilk normality check on differences: p={stats.shapiro(d).pvalue:.6g}")
    print("Assume independent specimens; random order and no carryover are design statements.")
    mean = float(np.mean(d))
    se = float(stats.sem(d))
    half = float(stats.t.ppf(0.975, n-1) * se)
    print(json.dumps({'estimate': mean, 'lower': mean-half, 'upper': mean+half}))

if __name__ == '__main__':
    main(sys.argv[1])
