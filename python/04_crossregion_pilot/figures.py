"""
Cross-region figures: model comparison bars and region-by-region chart.
Run from the repository root.
"""
import pandas as pd, numpy as np, json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
O='results/04_crossregion_pilot/'
S='#fcfcfb'; T1='#1b1f24'; T2='#4a4f57'; G='#e4e3df'; B='#2a78d6'; GR='#a9a8a2'; GRD='#6f6e69'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':17,'axes.edgecolor':T2,'axes.labelcolor':T2,'xtick.color':T2,'ytick.color':T2,'axes.linewidth':1.2})
M=pd.read_csv(O+'crossregion_metrics.csv',index_col=0); bt=json.load(open(O+'crossregion_boot.json'))
keys=['C','CW','E','H']; names=['Conventional','Conventional\n+ weather','Embedding\nonly','Embedding\n+ conventional\n+ weather']
cols=[GR,GRD,'#7fb0ea',B]
fig,ax=plt.subplots(figsize=(9.4,7.0),facecolor=S); ax.set_facecolor(S); x=np.arange(4)
v=[M.loc[f'LOFO_RF_{k}','R2'] for k in keys]; lo=[bt['RF'][k][0] for k in keys]; hi=[bt['RF'][k][1] for k in keys]
ax.bar(x,v,width=.62,color=cols,edgecolor=S,lw=2)
ax.errorbar(x,v,yerr=[np.array(v)-lo,np.array(hi)-v],fmt='none',ecolor=T1,elinewidth=1.8,capsize=7)
g=[M.loc[f'LOFO_GBM_{k}','R2'] for k in keys]
ax.scatter(x+0.0,g,marker='D',s=70,color=S,edgecolor=T1,lw=1.8,zorder=5,label='Gradient boosting')
for xi,vi,h,k in zip(x,v,hi,keys):
    ax.text(xi,max(h,vi)+0.015,f'{vi:.2f}',ha='center',color=T1,fontsize=18,fontweight='bold')
    ax.text(xi,-0.012,f'AUC {M.loc[f"LOFO_RF_{k}","AUC"]:.2f}',ha='center',color=T2,fontsize=14,va='top')
ax.set_xticks(x); ax.set_xticklabels(names,color=T1,fontsize=15); ax.tick_params(axis='x',pad=8,length=0); ax.spines['bottom'].set_visible(False)
ax.set_ylabel('R² on held-out fires (Random Forest)'); ax.axhline(0,color=T2,lw=1.2)
ymin=-0.055; ax.set_ylim(ymin,max(hi)+0.07)
ax.grid(axis='y',color=G,lw=.9); ax.set_axisbelow(True)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
ax.legend(loc='upper left',frameon=False,fontsize=14,labelcolor=T1)
fig.tight_layout(pad=.4); fig.savefig(O+'cr_models.png',dpi=200,facecolor=S)

L=pd.read_csv(O+'crossregion_loro_r.csv',index_col=0).sort_values('H')
fig,ax=plt.subplots(figsize=(8.6,7.0),facecolor=S); ax.set_facecolor(S); y=np.arange(len(L))
for yi,(r,row) in zip(y,L.iterrows()):
    if abs(row.H-row.CW)<0.03: continue
    ax.annotate('',xy=(row.H,yi),xytext=(row.CW,yi),arrowprops=dict(arrowstyle='-|>',color=B if row.H>row.CW else '#c3c2b7',lw=2.4,mutation_scale=16),zorder=2)
ax.scatter(L.CW,y,s=130,color=GRD,edgecolor=S,lw=2,zorder=3,label='Conventional + weather')
ax.scatter(L.H,y,s=130,color=B,edgecolor=S,lw=2,zorder=4,label='+ embedding')
ax.set_yticks(y); ax.set_yticklabels(L.index,color=T1,fontsize=15)
ax.set_xlim(0,0.55); ax.set_xlabel('Correlation in the held-out region (r)')
ax.grid(axis='x',color=G,lw=.9); ax.set_axisbelow(True)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
ax.legend(loc='lower right',frameon=False,fontsize=14,labelcolor=T1)
fig.tight_layout(pad=.4); fig.savefig(O+'cr_regions.png',dpi=200,facecolor=S)
