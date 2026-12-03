#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

df = pd.read_csv(sys.argv[1])
if df[['unit', 'condition', 'outcome']].isna().any().any():
    raise ValueError("Missing unit, condition, or outcome")
if set(df['condition'].unique()) != {'A', 'B'}:
    raise ValueError("Expected conditions A and B")
if (df.groupby('unit')['condition'].nunique() != 1).any():
    raise ValueError("Each plant must belong to exactly one condition")
plants = df.groupby(['unit', 'condition'], as_index=False)['outcome'].mean()
a = plants.loc[plants.condition == 'A', 'outcome'].to_numpy(dtype=float)
b = plants.loc[plants.condition == 'B', 'outcome'].to_numpy(dtype=float)
if len(a) < 2 or len(b) < 2 or not np.isfinite(np.r_[a, b]).all():
    raise ValueError("Need at least two plants per condition and finite outcomes")
estimate = b.mean() - a.mean()
va = a.var(ddof=1) / len(a)
vb = b.var(ddof=1) / len(b)
se = np.sqrt(va + vb)
if se == 0:
    lower = upper = estimate
else:
    df_welch = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    margin = t.ppf(0.975, df_welch) * se
    lower, upper = estimate - margin, estimate + margin
print(json.dumps({'estimate': float(estimate), 'lower': float(lower), 'upper': float(upper)}))
