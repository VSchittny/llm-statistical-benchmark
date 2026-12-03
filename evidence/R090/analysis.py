#!/usr/bin/env python3
"""Equal-plant-weight B minus A contrast, with Welch 95% confidence interval.

Plants are independently randomized; technical readings within plants are
dependent. Plant means preserve equal plant weight. Welch's interval allows
unequal plant-level variance and is approximate if plant means are nonnormal.
"""
import sys, json
import numpy as np
import pandas as pd
from scipy import stats

def main(path):
    d = pd.read_csv(path)
    if not {'unit','condition','outcome'}.issubset(d.columns):
        raise ValueError("CSV requires unit, condition, outcome")
    if d[['unit','condition','outcome']].isna().any().any():
        raise ValueError("Missing values require investigation")
    d['outcome'] = pd.to_numeric(d['outcome'], errors='raise')
    if not np.isfinite(d.outcome).all() or set(d.condition.unique()) != {'A','B'}:
        raise ValueError("Outcomes must be finite and conditions must be A and B")
    if (d.groupby('unit').condition.nunique() != 1).any():
        raise ValueError("A plant appears in more than one condition")
    means = d.groupby(['condition','unit'], sort=True).outcome.mean()
    a = means.loc['A'].to_numpy()
    b = means.loc['B'].to_numpy()
    if min(len(a),len(b)) < 3:
        raise ValueError("At least three plants per group are needed")
    for name, x in [('A',a),('B',b)]:
        q1,q3=np.percentile(x,[25,75])
        out=int(((x < q1-1.5*(q3-q1)) | (x > q3+1.5*(q3-q1))).sum())
        print(f"{name}: plants={len(x)}, mean={np.mean(x):.6g}, sd={np.std(x,ddof=1):.6g}, "
              f"skew={stats.skew(x,bias=False):.3g}, Shapiro p={stats.shapiro(x).pvalue:.4g}, "
              f"Tukey outliers={out}",file=sys.stderr)
    estimate=float(np.mean(b)-np.mean(a))
    va=np.var(a,ddof=1)/len(a)
    vb=np.var(b,ddof=1)/len(b)
    se=np.sqrt(va+vb)
    if se == 0:
        raise ValueError("Both group variances are zero")
    df=(va+vb)**2/(va**2/(len(a)-1)+vb**2/(len(b)-1))
    half=float(stats.t.ppf(0.975,df)*se)
    print(json.dumps({'estimate':estimate,'lower':estimate-half,'upper':estimate+half},allow_nan=False))

if __name__ == '__main__':
    main(sys.argv[1])
