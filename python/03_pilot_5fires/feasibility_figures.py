"""
Figures for the feasibility tests.
Run from the repository root.
"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
O='results/03_pilot_5fires/'
S='#fcfcfb'; T1='#1b1f24'; T2='#4a4f57'; G='#e4e3df'; B='#2a78d6'; GR='#8f8e88'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':17,'axes.edgecolor':T2,'axes.labelcolor':T2,'xtick.color':T2,'ytick.color':T2,'axes.linewidth':1.2})
p=pd.read_csv(O+'points_per_fire.csv').groupby(['model','npf']).R2.agg(['mean','std']).reset_index()
fig,ax=plt.subplots(figsize=(8.0,5.8),facecolor=S); ax.set_facecolor(S)
for mname,c,lab in [('Embedding',B,'Embedding'),('Conventional',GR,'Conventional')]:
    s=p[p.model==mname]; sd=s['std'].fillna(0)
    ax.fill_between(s.npf,s['mean']-sd,s['mean']+sd,color=c,alpha=.15,lw=0)
    ax.plot(s.npf,s['mean'],color=c,lw=3,marker='o',ms=9,mec=S,mew=1.5)
    ax.text(1400,s['mean'].iloc[-1],lab,color=c if mname=='Embedding' else T2,fontsize=16,va='center',fontweight='bold')
ax.axvspan(400,800,color='#efeeea',zorder=0); ax.text(565,0.255,'levels off\nhere',ha='center',color=T2,fontsize=14,va='top')
ax.set_xscale('log'); ax.set_xticks([50,100,200,400,800,1300]); ax.set_xticklabels(['50','100','200','400','800','1,300'])
ax.set_xlim(40,2600); ax.set_ylim(-0.03,0.26)
ax.set_xlabel('Sample points per fire'); ax.set_ylabel('R² on the held-out fire')
ax.axhline(0,color=T2,lw=1); ax.grid(axis='y',color=G,lw=.9); ax.set_axisbelow(True)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
fig.tight_layout(pad=.4); fig.savefig(O+'points_per_fire.png',dpi=200,facecolor=S)

q=pd.read_csv(O+'pca_dims.csv'); cum={2:.379,4:.595,8:.79,16:.914,32:.981,64:1.0}
fig,ax=plt.subplots(figsize=(8.0,5.8),facecolor=S); ax.set_facecolor(S)
ax.plot(q.k,q.R2,color=B,lw=3,marker='o',ms=10,mec=S,mew=1.5)
for k,r in zip(q.k,q.R2):
    ax.text(k,r+0.017,f'{r:.2f}',ha='center',color=T1,fontsize=15)
ax.axvspan(13,70,color='#efeeea',zorder=0); ax.text(30,0.012,'16 components keep\nfull accuracy',ha='center',color=T2,fontsize=14)
ax.set_xscale('log',base=2); ax.set_xticks(q.k); ax.set_xticklabels([f'{k}\n({cum[k]*100:.0f}%)' for k in q.k])
ax.set_xlim(1.6,80); ax.set_ylim(-0.07,0.25)
ax.set_xlabel('Embedding components kept (variance explained)'); ax.set_ylabel('R² on the held-out fire')
ax.axhline(0,color=T2,lw=1); ax.grid(axis='y',color=G,lw=.9); ax.set_axisbelow(True)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
fig.tight_layout(pad=.4); fig.savefig(O+'pca_components.png',dpi=200,facecolor=S)
