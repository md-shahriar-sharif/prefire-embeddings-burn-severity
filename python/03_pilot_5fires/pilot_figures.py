"""
5-fire pilot figures: model comparison and Walker Fire observed vs predicted map.
Run from the repository root.
"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
r=pd.read_csv('results/03_pilot_5fires/pilot_results.csv'); r=r[r.family=='RF'].set_index('model')
S='#fcfcfb'; T1='#0b0b0b'; T2='#52514e'; G='#e4e3df'; B='#2a78d6'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.edgecolor':T2,'axes.labelcolor':T2,'xtick.color':T2,'ytick.color':T2})
models=['Conventional','Embedding','Hybrid']; fires=['FRENCH','HOG','SHEEP','TAMARACK','WALKER']
fig,ax=plt.subplots(figsize=(10,6),facecolor=S); ax.set_facecolor(S)
x=np.arange(3)
for f in fires:
    v=[r.loc[m,f'R2_{f}'] for m in models]
    ax.plot(x,v,color='#c3c2b7',lw=1.5,zorder=2); ax.scatter(x,v,s=40,color='#c3c2b7',edgecolor=S,lw=1.5,zorder=3)
    off={'WALKER':0.012,'HOG':-0.012}.get(f,0)
    ax.text(2.08,v[2]+off,f.title(),va='center',color=T2,fontsize=9.5)
pool=[r.loc[m,'R2_pooled'] for m in models]
ax.plot(x,pool,color=B,lw=2.5,zorder=4); ax.scatter(x,pool,s=110,color=B,edgecolor=S,lw=2,zorder=5)
ax.axhline(0,color=T2,lw=1)
ax.set_xticks(x); names=['Conventional\n(pre-fire indices + terrain)','Embedding only\n(AlphaEarth, year before)','Hybrid\n(both)']
ax.set_xticklabels([f'{n}\n\nR² = {r.loc[m,"R2_pooled"]:.2f}   AUC = {r.loc[m,"AUC_high"]:.2f}' for n,m in zip(names,models)],color=T1)
ax.set_xlim(-0.5,2.45); ax.set_ylabel('R² on the held-out fire')
ax.grid(axis='y',color=G,lw=.8); ax.set_axisbelow(True)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
ax.set_title('Pilot (5 Sierra fires): the pre-fire embedding predicts severity on unseen fires better than conventional predictors',loc='left',color=T1,fontsize=12.5,fontweight='bold',pad=40,wrap=True)
ax.text(0,1.03,'Random Forest, leave-one-fire-out, 8,153 points. Blue = all held-out points pooled; grey = each fire.\nAUC = detecting high severity (RBR ≥ 298).',transform=ax.transAxes,color=T2,fontsize=9.5)
fig.tight_layout(); fig.savefig('results/03_pilot_5fires/pilot_model_comparison.png',dpi=200,facecolor=S)

# Map: Walker
p=pd.read_csv('data/processed/pilot_predictions.csv'); w=p[p.fire=='WALKER']
cmap=LinearSegmentedColormap.from_list('sev',['#fdf1e8','#f6b48f','#eb6834','#b23a12','#5c1a05'])
fig,axs=plt.subplots(1,3,figsize=(15,5.6),facecolor=S,sharex=True,sharey=True)
cols=[('RBR','Observed severity (RBR)'),('pred_RF_Embedding','Predicted: embedding only'),('pred_RF_Conventional','Predicted: conventional only')]
for a,(c,t) in zip(axs,cols):
    a.set_facecolor(S); sc=a.scatter(w.lon,w.lat,c=w[c].clip(0,500),cmap=cmap,vmin=0,vmax=500,s=9,lw=0)
    a.set_title(t,loc='left',color=T1,fontsize=12,fontweight='bold'); a.set_aspect(1/np.cos(np.deg2rad(w.lat.mean())))
    a.set_xticks([]); a.set_yticks([])
    for sp in a.spines.values(): sp.set_visible(False)
from scipy.stats import pearsonr
re=pearsonr(w.RBR,w.pred_RF_Embedding)[0]; rc=pearsonr(w.RBR,w.pred_RF_Conventional)[0]
axs[1].text(0.02,0.02,f'r = {re:.2f}',transform=axs[1].transAxes,color=T1,fontsize=11)
axs[2].text(0.02,0.02,f'r = {rc:.2f}',transform=axs[2].transAxes,color=T1,fontsize=11)
cb=fig.colorbar(sc,ax=axs,fraction=0.02,pad=0.01); cb.set_label('RBR (low → high severity)',color=T2); cb.outline.set_visible(False)
fig.suptitle('Walker Fire (2019), never seen in training: observed vs. predicted severity',x=0.01,ha='left',color=T1,fontsize=14,fontweight='bold')
fig.text(0.01,0.02,'Each dot is a 30 m forest sample point. Model trained on the other 4 pilot fires. Same colour scale in all panels.',color=T2,fontsize=9.5)
fig.savefig('results/03_pilot_5fires/pilot_walker_map.png',dpi=200,facecolor=S,bbox_inches='tight')
print(re,rc)
