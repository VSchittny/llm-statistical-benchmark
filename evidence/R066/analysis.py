#!/usr/bin/env python3
import json
import sys
import numpy as np
import pandas as pd
from scipy import stats

def main():
    data = pd.read_csv(sys.argv[1])
    if data[['unit', 'condition', 'outcome']].isna().any().any():
        raise ValueError("Missing values in required columns")
    if not set(data['condition'].unique()) == {'A', 'B'}:
        raise ValueError("Expected exactly conditions A and B")
    if (data.groupby('unit')['condition'].nunique() != 1).any():
        raise ValueError("Each unit must belong to one condition")
    plant = data.groupby(['condition', 'unit'], as_index=False)['outcome'].mean()
    a = plant.loc[plant['condition'] == 'A', 'outcome'].to_numpy()
    b = plant.loc[plant['condition'] == 'B', 'outcome'].to_numpy()
    if len(a) < 2 or len(b) < 2:
        raise ValueError("At least two plants per condition are required")
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = np.sqrt(va + vb)
    df = (va + vb)**2 / (va**2 / (len(a)-1) + vb**2 / (len(b)-1))
    estimate = np.mean(b) - np.mean(a)
    margin = stats.t.ppf(0.975, df) * se
    print(json.dumps({'estimate': float(estimate), 'lower': float(estimate-margin), 'upper': float(estimate+margin)}))

if __name__ == '__main__':
    main()
