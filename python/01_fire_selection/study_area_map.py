"""
Map of the October fire inventory (California + Arizona-New Mexico).
Run from the repository root.
"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.basemap import Basemap
d=pd.read_csv('data/fire_lists/fire_inventory_forest_2018_2024.csv')
d['lat']=d.Event_ID.str[2:7].astype(float)/1000; d['lon']=-d.Event_ID.str[7:13].astype(float)/1000
S='#fcfcfb'; T1='#0b0b0b'; T2='#52514e'
col={'CA':'#eb6834','AZNM':'#2a78d6'}
fig,ax=plt.subplots(figsize=(11,7.2),facecolor=S); ax.set_facecolor(S)
m=Basemap(projection='lcc',lat_0=36,lon_0=-114,llcrnrlon=-124.9,llcrnrlat=31.0,urcrnrlon=-102.6,urcrnrlat=42.2,resolution='i',ax=ax)
m.fillcontinents(color='#efeeea',lake_color=S); m.drawmapboundary(fill_color='#e8eef5',linewidth=0)
m.drawcoastlines(color='#a9a8a2',linewidth=0.6); m.drawcountries(color='#a9a8a2',linewidth=0.6); m.drawstates(color='#c3c2b7',linewidth=0.6)
for r,lab in [('CA',f'California — {sum(d.region=="CA")} forest fires (train & test)'),('AZNM',f'Arizona–New Mexico Mtns — {sum(d.region=="AZNM")} fires (transfer test)')]:
    s=d[d.region==r]; x,y=m(s.lon.values,s.lat.values)
    ax.scatter(x,y,s=np.clip(np.sqrt(s.area_ha)/2.2,8,300),color=col[r],alpha=.75,edgecolor=S,lw=.8,label=lab,zorder=4)
pil={'CA4005312066920190904':'Walker','CA4027912076220200817':'Sheep','CA4042112086320200718':'Hog','CA3862811985720210704':'Tamarack','CA3568711855020210818':'French'}
off={'Walker':(14,-6),'Sheep':(-52,0),'Hog':(14,6),'Tamarack':(14,0),'French':(14,-6)}
for eid,name in pil.items():
    s=d[d.Event_ID==eid].iloc[0]; x,y=m(s.lon,s.lat)
    ax.scatter(x,y,s=150,facecolor='none',edgecolor=T1,lw=1.6,zorder=5)
    ax.annotate(name,(x,y),xytext=off[name],textcoords='offset points',fontsize=9.5,color=T1,va='center',zorder=6)
for t,lo,la in [('CALIFORNIA',-116.3,35.9),('NEVADA',-116.9,39.6),('ARIZONA',-111.8,33.0),('NEW MEXICO',-106.1,34.0),('UTAH',-111.6,39.7)]:
    x,y=m(lo,la); ax.text(x,y,t,color='#a9a8a2',fontsize=9,ha='center',fontweight='bold',zorder=3)
x,y=m(-123.7,33.4); ax.scatter([],[],s=150,facecolor='none',edgecolor=T1,lw=1.6,label='5 pilot fires (circled)')
for sp in ax.spines.values(): sp.set_visible(False)
ax.legend(loc='lower left',frameon=True,facecolor=S,edgecolor='#e4e3df',fontsize=10,labelcolor=T1,markerscale=.9)
ax.text(0.99,0.01,'Dot size ∝ fire area. Source: MTBS 2018–2024, ≥50% forest (LANDFIRE).',transform=ax.transAxes,ha='right',fontsize=8.5,color=T2)
fig.tight_layout(pad=0.3); fig.savefig('results/01_fire_selection/study_area_map_ca_aznm.png',dpi=200,facecolor=S)
