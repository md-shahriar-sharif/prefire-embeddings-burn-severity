"""
High-severity detection (RBR >= 298) in the 35-fire cross-region pilot, plus region-level
correlation for the leave-one-region-out test.

Run from the repository root after python/crossregion/models.py:
    python python/crossregion/high_severity.py
Input : data/processed/crossregion_predictions.csv
Output: results/04_crossregion_pilot/high_severity.json
        results/04_crossregion_pilot/crossregion_loro_r.csv   (used by figures.py)
"""
import json
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score

p = pd.read_csv('data/processed/crossregion_predictions.csv')
y = (p.RBR >= 298).astype(int).values
fires = p.fire.unique()
idx = {f: np.where(p.fire.values == f)[0] for f in fires}
rng = np.random.default_rng(1)
out = {'share_high_severity': round(float(y.mean()), 3)}

for fam in ['RF', 'GBM']:
    a, b = p[f'LOFO_{fam}_CW'].values, p[f'LOFO_{fam}_H'].values      # conventional+weather vs all
    dA, dP = [], []
    for _ in range(2000):                                           # bootstrap over fires
        s = np.concatenate([idx[f] for f in rng.choice(fires, len(fires))])
        if y[s].min() == y[s].max():
            continue
        dA.append(roc_auc_score(y[s], b[s]) - roc_auc_score(y[s], a[s]))
        dP.append(average_precision_score(y[s], b[s]) - average_precision_score(y[s], a[s]))
    out[fam] = {
        'AUC_CW': round(roc_auc_score(y, a), 3), 'AUC_H': round(roc_auc_score(y, b), 3),
        'dAUC_95ci': np.percentile(dA, [2.5, 50, 97.5]).round(3).tolist(),
        'PRAUC_CW': round(average_precision_score(y, a), 3), 'PRAUC_H': round(average_precision_score(y, b), 3),
        'dPRAUC_95ci': np.percentile(dP, [2.5, 50, 97.5]).round(3).tolist(),
        'LORO_AUC_CW': round(roc_auc_score(y, p[f'LORO_{fam}_CW']), 3),
        'LORO_AUC_H': round(roc_auc_score(y, p[f'LORO_{fam}_H']), 3),
    }

# leave-one-region-out: correlation between predicted and observed severity in each held-out region
r = p.groupby('region').apply(lambda g: pd.Series(
    {k: np.corrcoef(g.RBR, g[f'LORO_RF_{k}'])[0, 1] for k in ['C', 'CW', 'E', 'H']}
    | {'meanRBR': g.RBR.mean(), 'meanpredH': g.LORO_RF_H.mean()}), include_groups=False)
r.round(3).to_csv('results/04_crossregion_pilot/crossregion_loro_r.csv')

json.dump(out, open('results/04_crossregion_pilot/high_severity.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
print(r.round(3))
