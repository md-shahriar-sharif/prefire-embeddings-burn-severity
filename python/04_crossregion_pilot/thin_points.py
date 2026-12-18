"""
Cross-region pilot: thin points to >= 90 m apart, max 500 per fire.
Run from the repository root.
"""
import pandas as pd, numpy as np
d=pd.read_csv('data/exports/step4_crossregion_samples.csv')
rng=np.random.default_rng(0); keep=[]
for f,g in d.groupby('fire'):
    lat0=g.lat.mean(); x=(g.lon.values-g.lon.mean())*111320*np.cos(np.deg2rad(lat0)); y=(g.lat.values-lat0)*110540
    idx=rng.permutation(len(g)); kx=[];ky=[];ki=[]
    for i in idx:
        if kx and np.min((np.array(kx)-x[i])**2+(np.array(ky)-y[i])**2)<90**2: continue
        kx.append(x[i]); ky.append(y[i]); ki.append(g.index[i])
        if len(ki)>=500: break
    keep+=ki
t=d.loc[keep].copy()
t['region']=t.eco.replace({'Klamath Mountains/California High North Coast Range':'Klamath Mountains','Arizona/New Mexico Mountains':'Arizona–NM Mountains'})
t.to_csv('data/processed/crossregion_thinned.csv',index=False)
print(len(d),'->',len(t)); print(t.groupby('fire').size().describe().round(0))
