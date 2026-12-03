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
        raise ValueError("Expected only conditions A and B")
    if df.duplicated(['unit', 'condition']).any():
        raise ValueError("Duplicate unit-condition measurement")
    pairs = df.pivot(index='unit', columns='condition', values='outcome')
    if pairs[['A', 'B']].isna().any().any() or len(pairs) < 2:
        raise ValueError("At least two complete pairs are required")
    differences = pairs['B'].to_numpy(dtype=float) - pairs['A'].to_numpy(dtype=float)
    if not np.isfinite(differences).all():
        raise ValueError("Outcomes must be finite")
    estimate = float(np.mean(differences))
    margin = float(stats.t.ppf(0.975, len(differences)-1) * stats.sem(differences))
    print(json.dumps({'estimate': estimate, 'lower': estimate-margin, 'upper': estimate+margin}, allow_nan=False))

if __name__ == '__main__':
    main()
