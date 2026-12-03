import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    data = pd.read_csv(sys.argv[1])
    if data[['unit', 'condition', 'outcome']].isna().any().any():
        raise ValueError("Missing unit, condition, or outcome")
    if set(data['condition'].unique()) != {'A', 'B'}:
        raise ValueError("Expected conditions A and B")
    if (data.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    means = data.groupby(['condition', 'unit'])['outcome'].mean()
    a = means.loc['A'].to_numpy(dtype=float)
    b = means.loc['B'].to_numpy(dtype=float)
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition are required")
    va = np.var(a, ddof=1) / len(a)
    vb = np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        raise ValueError("Cannot compute Welch interval with zero standard error")
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    estimate = np.mean(b) - np.mean(a)
    margin = stats.t.ppf(0.975, df) * se
    print(json.dumps({'estimate': float(estimate), 'lower': float(estimate-margin),
                      'upper': float(estimate+margin)}))

if __name__ == '__main__':
    main()
