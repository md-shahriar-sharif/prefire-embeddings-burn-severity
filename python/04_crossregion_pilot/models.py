"""
Cross-region pilot models: 4 predictor sets x 2 algorithms x (leave-one-fire-out, leave-one-region-out). ~30 min on 2 CPUs.
Run from the repository root.
"""
import pandas as pd, numpy as np, time
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
d=pd.read_csv('data/processed/crossregion_thinned.csv').reset_index(drop=True)
conv=['NBR_pre','NDVI_pre','NDMI_pre','elev','slope','northness','eastness']; wx=['erc','vpd','vs']; emb=[f'A{i:02d}' for i in range(64)]
sets={'C':conv,'CW':conv+wx,'E':emb,'H':conv+wx+emb}
fams={'RF':lambda: RandomForestRegressor(n_estimators=200,min_samples_leaf=5,max_features=0.33,max_samples=0.5,n_jobs=-1,random_state=0),
      'GBM':lambda: HistGradientBoostingRegressor(max_iter=300,learning_rate=0.05,min_samples_leaf=20,random_state=0)}
out=d[['fire','region','year','lon','lat','RBR']].copy()
for scheme,key in [('LOFO','fire'),('LORO','region')]:
    for fam,mk in fams.items():
        for s,cols in sets.items():
            t=time.time(); p=np.zeros(len(d))
            for g in d[key].unique():
                te=(d[key]==g).values
                p[te]=mk().fit(d.loc[~te,cols].values,d.RBR.values[~te]).predict(d.loc[te,cols].values)
            out[f'{scheme}_{fam}_{s}']=p; print(scheme,fam,s,round(time.time()-t),flush=True)
            out.to_csv('data/processed/crossregion_predictions.csv',index=False)
print('DONE')
