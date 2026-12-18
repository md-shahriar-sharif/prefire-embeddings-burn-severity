"""
Cross-region pilot metrics: R2, AUC, within/between fire skill, fire-level bootstrap CIs, per-fire and per-region results.
Run from the repository root.
"""
import pandas as pd, numpy as np, json
from sklearn.metrics import r2_score, roc_auc_score
p=pd.read_csv('data/processed/crossregion_predictions.csv'); y=p.RBR.values; hi=(y>=298).astype(int)
cols=[c for c in p.columns if c.startswith(('LOFO','LORO'))]
def metrics(c):
    pr=p[c].values
    fm=p.groupby('fire').agg(o=('RBR','mean'),q=(c,'mean'))
    oc=y-p.groupby('fire').RBR.transform('mean').values; qc=pr-p.groupby('fire')[c].transform('mean').values
    perfire=p.groupby('fire').apply(lambda g: np.corrcoef(g.RBR,g[c])[0,1],include_groups=False)
    return dict(R2=r2_score(y,pr),AUC=roc_auc_score(hi,pr),r_perfire_median=float(perfire.median()),
                within_R2=r2_score(oc,qc),between_r=float(np.corrcoef(fm.o,fm.q)[0,1]))
M=pd.DataFrame({c:metrics(c) for c in cols}).T.round(3); print(M.to_string()); M.to_csv('results/04_crossregion_pilot/crossregion_metrics.csv')
# fire bootstrap of pooled R2 differences (LOFO, RF and GBM)
fires=p.fire.unique(); rng=np.random.default_rng(1); idx={f:np.where(p.fire.values==f)[0] for f in fires}
res={}
for fam in ['RF','GBM']:
    B=[]
    for b in range(2000):
        s=np.concatenate([idx[f] for f in rng.choice(fires,len(fires))])
        r={k:r2_score(y[s],p[f'LOFO_{fam}_{k}'].values[s]) for k in ['C','CW','E','H']}
        B.append(r)
    B=pd.DataFrame(B)
    res[fam]={k:np.percentile(B[k],[2.5,97.5]).round(3).tolist() for k in B}
    res[fam]['dHvsCW']=np.percentile(B.H-B.CW,[2.5,50,97.5]).round(3).tolist()
    res[fam]['dEvsC']=np.percentile(B.E-B.C,[2.5,50,97.5]).round(3).tolist()
    res[fam]['p_HgtCW']=float((B.H>B.CW).mean())
print(json.dumps(res,indent=1))
# per-fire wins (LOFO RF)
pf=p.groupby('fire').apply(lambda g: pd.Series({k:r2_score(g.RBR,g[f'LOFO_RF_{k}']) for k in ['C','CW','E','H']}),include_groups=False)
pf['region']=p.groupby('fire').region.first()
print('H beats CW in',(pf.H>pf.CW).sum(),'of',len(pf),' E beats C in',(pf.E>pf.C).sum())
pf.round(3).to_csv('results/04_crossregion_pilot/crossregion_perfire.csv')
# LORO per region R2
lr=p.groupby('region').apply(lambda g: pd.Series({k:r2_score(g.RBR,g[f'LORO_RF_{k}']) for k in ['C','CW','E','H']}|{'AUC_H':roc_auc_score((g.RBR>=298),g['LORO_RF_H']) if (g.RBR>=298).sum()>5 else np.nan,'meanRBR':g.RBR.mean(),'sdRBR':g.RBR.std()}),include_groups=False)
print(lr.round(3).to_string()); lr.round(3).to_csv('results/04_crossregion_pilot/crossregion_loro.csv')
json.dump(res,open('results/04_crossregion_pilot/crossregion_boot.json','w'),indent=1)
