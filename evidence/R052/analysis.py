import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

def main():
    df = pd.read_csv(sys.argv[1])
    if df[['unit', 'condition', 'outcome']].isna().any().any():
        raise ValueError("Missing values in required columns")
    if set(df['condition']) != {'A', 'B'}:
        raise ValueError("Conditions must be A and B")
    if df.duplicated(['unit', 'condition']).any():
        raise ValueError("Duplicate specimen-condition measurements")
    paired = df.pivot(index='unit', columns='condition', values='outcome')
    if paired[['A', 'B']].isna().any().any() or len(paired) < 2:
        raise ValueError("At least two complete pairs are required")
    diff = (paired['B'] - paired['A']).to_numpy(dtype=float)
    if not np.isfinite(diff).all():
        raise ValueError("Outcomes must be finite")
    estimate = float(np.mean(diff))
    half_width = float(stats.t.ppf(0.975, len(diff)-1) * stats.sem(diff))
    print(json.dumps({'estimate': estimate, 'lower': estimate - half_width,
                      'upper': estimate + half_width}))

if __name__ == '__main__':
    main()
