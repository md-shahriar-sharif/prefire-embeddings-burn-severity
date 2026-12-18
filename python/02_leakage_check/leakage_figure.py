"""
Leakage check figure: leak score and fire score by ignition date.
Run from the repository root.
"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=pd.read_csv('data/exports/step2_leakage_check.csv')
d['leak']=d.simPre_ring-d.simPre_in; d['fire']=d.simFire_ring-d.simFire_in
S='#fcfcfb'; T1='#0b0b0b'; T2='#52514e'; G='#e4e3df'
col={'AZNM':'#2a78d6','CA':'#eb6834'}; lab={'AZNM':'Arizona–New Mexico (n=107)','CA':'California (n=101)'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.edgecolor':T2,'axes.labelcolor':T2,'xtick.color':T2,'ytick.color':T2})
fig,axes=plt.subplots(1,2,figsize=(13,5.6),sharey=True,facecolor=S)
mt=[91,121,152,182,213,244,274,305,335]; ml=['Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
panels=[('leak','A. Leak test: did the pre-fire embedding already change?','Change inside fire − change outside\n(t−2 → t−1, both BEFORE the fire)'),
        ('fire','B. Positive control: does the embedding see the fire?','Change inside fire − change outside\n(t−1 → t, ACROSS the fire)')]
for ax,(c,title,yl) in zip(axes,panels):
    ax.set_facecolor(S)
    ax.axvspan(90,152,color='#efeeea',zorder=0)
    ax.axhline(0,color=T2,lw=1,zorder=1)
    for r in ['CA','AZNM']:
        s=d[d.region==r]
        ax.scatter(s.doy,s[c],s=34,color=col[r],edgecolor=S,linewidth=1.2,alpha=.9,label=lab[r],zorder=3)
    ax.set_xticks(mt); ax.set_xticklabels(ml); ax.set_xlim(88,340)
    ax.grid(axis='y',color=G,lw=.8); ax.set_axisbelow(True)
    for sp in ['top','right']: ax.spines[sp].set_visible(False)
    ax.set_title(title,loc='left',color=T1,fontsize=12.5,fontweight='bold',pad=10)
    ax.set_xlabel('Ignition date')
axes[0].set_ylabel('Δ cosine similarity (ring − inside)')
axes[0].text(93,0.19,'Early season\n(Apr–May, 24 fires)',color=T2,fontsize=9.5,va='top')
axes[0].text(338,0.19,'Median ≈ 0.000\nEarly vs late: p = 0.57\nNo early-season excess',ha='right',va='top',color=T1,fontsize=10.5)
axes[1].text(338,0.19,'Median = 0.040\n88% of fires > 0\np < 10⁻³⁰',ha='right',va='top',color=T1,fontsize=10.5)
axes[1].legend(loc='upper left',frameon=False,fontsize=10,labelcolor=T1)
fig.suptitle('No sign that the year-before AlphaEarth embedding contains the fire (208 forest fires, 2019–2024)',x=0.01,ha='left',color=T1,fontsize=14,fontweight='bold')
fig.text(0.01,0.015,'Inside = forest pixels ≥150 m inside the MTBS perimeter; outside = forest ring 0.5–2.5 km away, other burns masked. Values above 0 mean the inside changed more than the surroundings.',color=T2,fontsize=9)
fig.tight_layout(rect=[0,0.04,1,0.94])
fig.savefig('results/02_leakage_check/leakage_check_figure.png',dpi=200,facecolor=S)
