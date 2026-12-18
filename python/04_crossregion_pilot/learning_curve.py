# Learning curve: does held-out accuracy keep rising with more training fires?
import pandas as pd, numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import r2_score
d=pd.read_csv('data/processed/crossregion_thinned.csv').reset_index(drop=True)
conv=['NBR_pre','NDVI_pre','NDMI_pre','elev','slope','northness','eastness']; wx=['erc','vpd','vs']; emb=[f'A{i:02d}' for i in range(64)]
sets={'CW':conv+wx,'H':conv+wx+emb}
fires=np.array(sorted(d.fire.unique())); rng=np.random.default_rng(7)
folds=np.array_split(rng.permutation(fires),5)
rows=[]
for k,test in enumerate(folds):
    pool=np.setdiff1d(fires,test); te=d.fire.isin(test).values
    for n in [4,8,14,21,28]:
        for rep in range(3 if n<28 else 1):
            tr_f=rng.choice(pool,n,replace=False); tr=d.fire.isin(tr_f).values
            for s,cols in sets.items():
                m=HistGradientBoostingRegressor(max_iter=300,learning_rate=0.05,min_samples_leaf=20,random_state=0).fit(d.loc[tr,cols],d.RBR[tr])
                rows.append(dict(fold=k,n=n,rep=rep,model=s,R2=r2_score(d.RBR[te],m.predict(d.loc[te,cols]))))
    print('fold',k,flush=True)
lc=pd.DataFrame(rows); lc.to_csv('results/04_crossregion_pilot/learning_curve.csv',index=False)
print(lc.groupby(['model','n']).R2.agg(['mean','std']).round(3))
