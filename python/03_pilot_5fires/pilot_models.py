"""
5-fire pilot: Random Forest / gradient boosting, leave-one-fire-out, 3 predictor sets.
Run from the repository root.
"""
import pandas as pd, numpy as np
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.metrics import r2_score, mean_squared_error, roc_auc_score
d=pd.read_csv('data/exports/step3_pilot_5fires_samples.csv')
conv=['NBR_pre','NDVI_pre','NDMI_pre','elev','slope','northness','eastness']
emb=[f'A{i:02d}' for i in range(64)]
sets={'Conventional':conv,'Embedding':emb,'Hybrid':conv+emb}
fires=sorted(d.fire.unique()); y=d.RBR.values
rows=[]; preds={}
for fam,mk in [('RF',lambda: RandomForestRegressor(n_estimators=300,min_samples_leaf=5,max_features=0.33,n_jobs=-1,random_state=0)),
               ('GBM',lambda: HistGradientBoostingRegressor(max_iter=300,learning_rate=0.05,min_samples_leaf=20,random_state=0))]:
  for name,cols in sets.items():
    p=np.zeros(len(d))
    for f in fires:
      tr=d.fire!=f; te=~tr
      m=mk().fit(d.loc[tr,cols],y[tr]); p[te]=m.predict(d.loc[te,cols])
    preds[(fam,name)]=p
    hi=(y>=298).astype(int)
    per=[r2_score(y[d.fire==f],p[d.fire==f]) for f in fires]
    rows.append(dict(family=fam,model=name,R2_pooled=r2_score(y,p),R2_mean_per_fire=np.mean(per),
      RMSE=mean_squared_error(y,p)**.5,AUC_high=roc_auc_score(hi,p),**{f'R2_{f}':r for f,r in zip(fires,per)}))
res=pd.DataFrame(rows).round(3); print(res.to_string())
res.to_csv('results/03_pilot_5fires/pilot_results.csv',index=False)
out=d[['fire','lon','lat','RBR']].copy()
for k,v in preds.items(): out[f'pred_{k[0]}_{k[1]}']=v
out.to_csv('data/processed/pilot_predictions.csv',index=False)
