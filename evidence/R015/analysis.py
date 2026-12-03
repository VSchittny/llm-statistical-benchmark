import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import t

data = pd.read_csv(sys.argv[1])
if data[['unit', 'condition', 'outcome']].isna().any().any():
    raise ValueError("Missing values in required columns")
if not set(data['condition'].unique()) == {'A', 'B'}:
    raise ValueError("Expected conditions A and B")
if (data.groupby('unit')['condition'].nunique() != 1).any():
    raise ValueError("Each plant must belong to one condition")
plants = data.groupby(['unit', 'condition'], as_index=False)['outcome'].mean()
a = plants.loc[plants.condition == 'A', 'outcome'].to_numpy(dtype=float)
b = plants.loc[plants.condition == 'B', 'outcome'].to_numpy(dtype=float)
if min(len(a), len(b)) < 2 or not np.isfinite(np.r_[a, b]).all():
    raise ValueError("Need at least two plants per group and finite outcomes")
estimate = float(b.mean() - a.mean())
va = np.var(a, ddof=1) / len(a)
vb = np.var(b, ddof=1) / len(b)
se = np.sqrt(va + vb)
if se == 0:
    lower = upper = estimate
else:
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    margin = t.ppf(0.975, df) * se
    lower, upper = float(estimate - margin), float(estimate + margin)
print(json.dumps({'estimate': estimate, 'lower': lower, 'upper': upper}, allow_nan=False))
