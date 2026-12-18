"""
Feasibility tests on the 5-fire pilot: points per fire, PCA of embeddings, within/between-fire variance, forest-only leakage, expected sample size.
Run from the repository root.
"""
import pandas as pd, numpy as np, json
from sklearn.ensemble import RandomForestRegressor
from sklearn.decomposition import PCA
from sklearn.metrics import r2_score, roc_auc_score
from scipy import stats
R={}
d=pd.read_csv('data/exports/step3_pilot_5fires_samples.csv')
conv=['NBR_pre','NDVI_pre','NDMI_pre','elev','slope','northness','eastness']; emb=[f'A{i:02d}' for i in range(64)]
fires=sorted(d.fire.unique())
# --- 1. variance decomposition ---
tot=d.RBR.var(ddof=0); between=d.groupby('fire').RBR.mean().pipe(lambda m:((m-d.RBR.mean())**2*d.groupby('fire').size()).sum()/len(d))
R['var_between_share']=between/tot; print('between-fire share of RBR variance',round(between/tot,4))
def rf(): return RandomForestRegressor(n_estimators=200,min_samples_leaf=5,max_features=0.33,n_jobs=-1,random_state=0)
def lofo(df,cols,transform=None):
    p=np.zeros(len(df))
    for f in fires:
        tr=(df.fire!=f).values; te=~tr
        Xtr=df.loc[tr,cols].values; Xte=df.loc[te,cols].values
        if transform: t=transform().fit(Xtr); Xtr=t.transform(Xtr); Xte=t.transform(Xte)
        p[te]=rf().fit(Xtr,df.RBR.values[tr]).predict(Xte)
    return r2_score(df.RBR,p), roc_auc_score((df.RBR>=298).astype(int),p)
# --- 2. points per fire ---
rows=[]
for npf in [50,100,200,400,800,1300]:
    for rep in range(3 if npf<1300 else 1):
        s=pd.concat([g.sample(min(npf,len(g)),random_state=rep) for _,g in d.groupby('fire')]).reset_index(drop=True)
        for name,cols in [('Embedding',emb),('Conventional',conv)]:
            r2,auc=lofo(s,cols); rows.append(dict(npf=npf,rep=rep,model=name,R2=r2,AUC=auc))
    print(npf,'done',flush=True)
ppf=pd.DataFrame(rows); ppf.to_csv('results/03_pilot_5fires/points_per_fire.csv',index=False)
print(ppf.groupby(['model','npf'])[['R2','AUC']].agg(['mean','std']).round(3))
# --- 3. PCA dimensionality ---
rows=[]
for k in [2,4,8,16,32,64]:
    if k==64: r2,auc=lofo(d,emb)
    else: r2,auc=lofo(d,emb,transform=lambda k=k:PCA(n_components=k,random_state=0))
    rows.append(dict(k=k,R2=r2,AUC=auc)); print('pca',k,round(r2,3),round(auc,3),flush=True)
pca=pd.DataFrame(rows); pca.to_csv('results/03_pilot_5fires/pca_dims.csv',index=False)
p=PCA().fit(d[emb].values); R['pca_var']=np.cumsum(p.explained_variance_ratio_)[[1,3,7,15,31]].round(3).tolist(); print('cum var',R['pca_var'])
# --- 4. leakage for forest-only fires ---
k=pd.read_csv('data/exports/step2_leakage_check.csv'); w=pd.read_csv('data/fire_lists/western_forest_only.csv')[['Event_ID','strict_frac']]
k=k.merge(w,on='Event_ID',how='left'); k['leak']=k.simPre_ring-k.simPre_in; k['fire']=k.simFire_ring-k.simFire_in
s=k[k.strict_frac>=0.5]; print('leak forest-only n',len(s),'missing',k.strict_frac.isna().sum())
early=s[s.doy<152]; late=s[(s.doy>=182)&(s.doy<=273)]
R['leak_fo']=dict(n=len(s),leak_median=float(s.leak.median()),wilcoxon_p=float(stats.wilcoxon(s.leak).pvalue),
   early_n=len(early),early_mean=float(early.leak.mean()),mwu_p=float(stats.mannwhitneyu(early.leak,late.leak).pvalue),
   fire_median=float(s.fire.median()),fire_pos=float((s.fire>0).mean()),fire_p=float(stats.wilcoxon(s.fire,alternative='greater').pvalue))
print(R['leak_fo'])
# --- 5. expected sample size for full run ---
f=pd.read_csv('data/fire_lists/forest_only_selected.csv')
cells=(f.area_ha*f.strict_frac/0.81)*0.6   # 90 m grid cells in forest, ~60% left after 100 m edge buffer and cloud masks (rough)
for cap in [250,500,1000]:
    R[f'pts_cap{cap}']={r:int(np.minimum(cells[f.role==r],cap).sum()) for r in ['train','test','transfer']}
print({k:v for k,v in R.items() if k.startswith('pts')})
json.dump(R,open('results/03_pilot_5fires/feasibility_stats.json','w'),indent=1,default=float)
