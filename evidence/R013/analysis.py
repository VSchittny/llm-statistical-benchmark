import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import t

def main():
    df = pd.read_csv(sys.argv[1])
    if df[['unit', 'condition', 'outcome']].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not set(df['condition'].unique()) == {'A', 'B'}:
        raise ValueError("Expected conditions A and B only")
    if (df.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("Each plant must belong to one condition")
    means = df.groupby(['unit', 'condition'], as_index=False)['outcome'].mean()
    a = means.loc[means.condition == 'A', 'outcome'].to_numpy()
    b = means.loc[means.condition == 'B', 'outcome'].to_numpy()
    if min(len(a), len(b)) < 2:
        raise ValueError("At least two plants per condition required")
    estimate = np.mean(b) - np.mean(a)
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        lower = upper = estimate
    else:
        df_w = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
        margin = t.ppf(0.975, df_w) * se
        lower, upper = estimate - margin, estimate + margin
    print(json.dumps({'estimate': float(estimate), 'lower': float(lower), 'upper': float(upper)}, allow_nan=False))

if __name__ == '__main__':
    main()
