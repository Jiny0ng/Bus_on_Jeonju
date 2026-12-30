import json, pandas as pd, numpy as np
from shapely.geometry import shape
from shapely.ops import transform
g=json.load(open('../data/external/HangJeongDong_ver20230701.geojson'))
F=[f for f in g['features'] if '전주시' in f['properties']['adm_nm']]
p=pd.read_csv('../data/processed/population_dong_2026.csv'); pop=dict(zip(p['구분'].str.replace(' ',''),p['인구수(계)'])); old=dict(zip(p['구분'].str.replace(' ',''),p['65세이상인구수(계)']))
KX=111320*np.cos(np.radians(35.83)); KY=110950
from shapely.ops import unary_union
MERGE={'금암1동':'금암동','금암2동':'금암동','송천1동':'송천1·2·3동','송천2동':'송천1·2·3동'}
for k in ['송천1동','송천2동','송천3동']:
    pop['송천1·2·3동']=pop.get('송천1·2·3동',0)+pop[k]; old['송천1·2·3동']=old.get('송천1·2·3동',0)+old[k]
G={}
for f in F:
    nm=f['properties']['adm_nm'].split()[-1]; G.setdefault(MERGE.get(nm,nm),[]).append(shape(f['geometry']))
out=[]; miss=[]
for nm,gs in G.items():
    s=unary_union(gs); m=transform(lambda x,y,z=None:((x-127.12)*KX,(y-35.83)*KY),s)
    if nm not in pop: miss.append(nm); continue
    sm=m.simplify(40); polys=[sm] if sm.geom_type=='Polygon' else list(sm.geoms)
    rings=[[c for xy in q.exterior.coords for c in (round(127.12+xy[0]/KX,5),round(35.83+xy[1]/KY,5))] for q in polys]
    out.append(dict(n=nm,p=int(pop[nm]),o=int(old[nm]),a=round(m.area/1e6,2),r=rings))
print(len(F),len(out),'miss',miss,'unused',sorted(set(pop)-{o['n'] for o in out}))
print(sorted([(round(o['p']/o['a']),o['n']) for o in out])[::6])
s='window.POP='+json.dumps(out,ensure_ascii=False,separators=(',',':'))+';'; open('../site/pop.js','w',encoding='utf8').write(s); print(len(s.encode())//1024,'KB')
