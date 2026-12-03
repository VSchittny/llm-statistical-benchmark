#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import t

data = pd.read_csv(sys.argv[1])
if data[['unit', 'condition', 'outcome']].isna().any().any():
    raise ValueError("Missing values in required columns")
if set(data['condition'].unique()) != {'A', 'B'}:
    raise ValueError("Expected exactly conditions A and B")
if (data.groupby('unit')['condition'].nunique() != 1).any():
    raise ValueError("Each plant must belong to one condition")
means = data.groupby(['condition', 'unit'], sort=True)['outcome'].mean()
a = means.loc['A'].to_numpy(dtype=float)
b = means.loc['B'].to_numpy(dtype=float)
if len(a) < 2 or len(b) < 2:
    raise ValueError("At least two plants per condition required")
estimate = float(b.mean() - a.mean())
va = a.var(ddof=1) / len(a)
vb = b.var(ddof=1) / len(b)
se = np.sqrt(va + vb)
df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
margin = float(t.ppf(0.975, df) * se)
print(json.dumps({'estimate': estimate, 'lower': estimate - margin, 'upper': estimate + margin}, allow_nan=False))
