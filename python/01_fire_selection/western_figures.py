"""
Western expansion: map of 587 forest-only fires, fires per ecoregion, literature comparison.
Run from the repository root.
"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.basemap import Basemap
O='results/01_fire_selection/'
S='#fcfcfb'; T1='#1b1f24'; T2='#4a4f57'; G='#e4e3df'
TR='#2a78d6'; TE='#eb6834'; TF='#1baf7a'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':17,'axes.edgecolor':T2,'axes.labelcolor':T2,'xtick.color':T2,'ytick.color':T2,'axes.linewidth':1.2})
d=pd.read_csv('data/fire_lists/western_forest_only.csv')
d['eco_code']=d.eco_code.astype(str)
d['lat']=d.Event_ID.str[2:7].astype(float)/1000; d['lon']=-d.Event_ID.str[7:13].astype(float)/1000
f=d[d.strict_frac>=0.5].copy()
f['role']=np.where(f.eco_code=='23','transfer',np.where(f.year<=2021,'train','test'))
f.to_csv('data/fire_lists/forest_only_selected.csv',index=False)
n=f.role.value_counts(); print(n, len(f))

# ---------- map ----------
fig,ax=plt.subplots(figsize=(8.8,9.0),facecolor=S); ax.set_facecolor(S)
m=Basemap(projection='lcc',lat_0=40,lon_0=-113,llcrnrlon=-125.6,llcrnrlat=30.6,urcrnrlon=-100.5,urcrnrlat=49.6,resolution='i',ax=ax)
m.fillcontinents(color='#efeeea',lake_color=S); m.drawmapboundary(fill_color='#e8eef5',linewidth=0)
m.drawcoastlines(color='#a9a8a2',linewidth=0.7); m.drawcountries(color='#a9a8a2',linewidth=0.8); m.drawstates(color='#c3c2b7',linewidth=0.7)
lab={'train':f'Training, 2018–2021 ({n["train"]} fires)','test':f'Temporal test, 2022–2024 ({n["test"]})','transfer':f'Transfer test, Arizona–New Mexico Mtns ({n["transfer"]})'}
for r,c in [('train',TR),('test',TE),('transfer',TF)]:
    s=f[f.role==r]; x,y=m(s.lon.values,s.lat.values)
    ax.scatter(x,y,s=np.clip(np.sqrt(s.area_ha)/2.0,10,330),color=c,alpha=.78,edgecolor=S,lw=.8,label=lab[r],zorder=4)
for t,lo,la in [('WA',-118.4,46.7),('OR',-118.6,43.1),('CA',-120.6,37.0),('NV',-116.8,39.4),('ID',-114.9,42.9),('MT',-108.2,46.3),('WY',-107.5,43.0),('UT',-113.1,38.9),('CO',-103.9,38.7),('AZ',-113.9,34.2),('NM',-104.3,33.6)]:
    x,y=m(lo,la); ax.text(x,y,t,color='#a9a8a2',fontsize=15,ha='center',fontweight='bold',zorder=3)
for sp in ax.spines.values(): sp.set_visible(False)
ax.legend(loc='lower left',frameon=True,facecolor=S,edgecolor=G,fontsize=13.5,labelcolor=T1,markerscale=.8,borderpad=.6)
fig.tight_layout(pad=0.2); fig.savefig(O+'west_map.png',dpi=200,facecolor=S)

# ---------- counts by ecoregion ----------
eco_short={'Arizona/New Mexico Mountains':'AZ–NM Mountains','Klamath Mountains/California High North Coast Range':'Klamath Mountains','Eastern Cascades Slopes and Foothills':'Eastern Cascades','Wasatch and Uinta Mountains':'Wasatch–Uinta'}
f['eco_s']=f.eco.map(lambda e: eco_short.get(e,e))
g=f.pivot_table(index='eco_s',columns='role',values='Event_ID',aggfunc='count',fill_value=0)
g['tot']=g.sum(axis=1); g=g.sort_values('tot',ascending=False)
top=g[g.tot>=14].copy(); other=g[g.tot<14].sum(); other.name=f'{(g.tot<14).sum()} smaller ecoregions'
top=pd.concat([top,other.to_frame().T]).iloc[::-1]
print(top)
fig,ax=plt.subplots(figsize=(9.6,7.6),facecolor=S); ax.set_facecolor(S)
y=np.arange(len(top)); left=np.zeros(len(top))
for r,c,lb in [('train',TR,'Training'),('test',TE,'Temporal test'),('transfer',TF,'Transfer test')]:
    v=top.get(r,pd.Series(0,index=top.index)).values
    ax.barh(y,v,left=left,color=c,height=.68,edgecolor=S,lw=2,label=lb); left+=v
for yi,t in zip(y,top.tot.values): ax.text(t+1.5,yi,str(int(t)),va='center',color=T1,fontsize=15)
ax.set_yticks(y); ax.set_yticklabels(top.index,color=T1,fontsize=15)
ax.set_xlabel('Forest fires, 2018–2024'); ax.set_xlim(0,max(top.tot)*1.12)
ax.grid(axis='x',color=G,lw=.9); ax.set_axisbelow(True)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
ax.legend(loc='lower right',frameon=False,fontsize=15,labelcolor=T1)
fig.tight_layout(pad=.4); fig.savefig(O+'west_ecoregions.png',dpi=200,facecolor=S)

# ---------- literature comparison ----------
lit=[('Ward-Baranyay et al. 2026',3,'#c3c2b7'),('Hakkenberg et al. 2024',42,'#c3c2b7'),('This study: California only',98,'#9fb9dc'),
     ('Klimas et al. 2025',203,'#c3c2b7'),('Picotte et al. 2021',234,'#c3c2b7'),('This study: western US',len(f),TR)]
fig,ax=plt.subplots(figsize=(9.6,5.6),facecolor=S); ax.set_facecolor(S)
y=np.arange(len(lit))[::-1]
for yi,(nm,v,c) in zip(y,lit):
    ax.barh(yi,v,color=c,height=.62); ax.text(v+8,yi,str(v),va='center',color=T1,fontsize=16,fontweight='bold' if 'western' in nm else 'normal')
ax.set_yticks(y); ax.set_yticklabels([l[0] for l in lit],color=T1,fontsize=15)
ax.set_xlabel('Number of fires'); ax.set_xlim(0,690)
ax.grid(axis='x',color=G,lw=.9); ax.set_axisbelow(True)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
fig.tight_layout(pad=.4); fig.savefig(O+'literature_comparison.png',dpi=200,facecolor=S)
