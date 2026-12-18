"""
Learning curve figure.
Run from the repository root.
"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
O='results/04_crossregion_pilot/'
S='#fcfcfb'; T1='#1b1f24'; T2='#4a4f57'; G='#e4e3df'; B='#2a78d6'; GRD='#6f6e69'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':17,'axes.edgecolor':T2,'axes.labelcolor':T2,'xtick.color':T2,'ytick.color':T2,'axes.linewidth':1.2})
lc=pd.read_csv(O+'learning_curve.csv')
# average reps within fold first, then mean and SE across the 5 folds
a=lc.groupby(['model','n','fold']).R2.mean().reset_index()
s=a.groupby(['model','n']).R2.agg(['mean','std','count']).reset_index(); s['se']=s['std']/np.sqrt(s['count'])
print(s.round(3))
fig,ax=plt.subplots(figsize=(8.6,7.0),facecolor=S); ax.set_facecolor(S)
for m,c,lab in [('CW',GRD,'Conventional + weather'),('H',B,'+ embedding')]:
    t=s[s.model==m]
    ax.fill_between(t.n,t['mean']-t.se,t['mean']+t.se,color=c,alpha=.15,lw=0)
    ax.plot(t.n,t['mean'],color=c,lw=3,marker='o',ms=10,mec=S,mew=1.5,label=lab)
ax.set_xticks([4,8,14,21,28]); ax.set_xlabel('Number of training fires'); ax.set_ylabel('R² on held-out fires')
ax.axhline(0,color=T2,lw=1.2); ax.grid(axis='y',color=G,lw=.9); ax.set_axisbelow(True)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
ax.legend(loc='upper left',frameon=False,fontsize=15,labelcolor=T1)
fig.tight_layout(pad=.4); fig.savefig(O+'learning_curve.png',dpi=200,facecolor=S)
