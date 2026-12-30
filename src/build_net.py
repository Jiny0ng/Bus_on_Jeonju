# 전주 버스 네트워크 구성: 정류장, 노선, 구간 형상, 배차간격, 존, 간선축
import pandas as pd, numpy as np, json, pickle, re
from scipy.spatial import cKDTree
import networkx as nx
P='../data/processed/'
st=pd.read_csv(P+'stops.csv',dtype={'stop_id':str}).drop_duplicates('stop_id').set_index('stop_id')
r=pd.read_csv(P+'routes.csv',dtype=str); rs=pd.read_csv(P+'route_stops.csv',dtype=str); tt=pd.read_csv(P+'timetable.csv',dtype=str)
rs['seq']=rs.seq.astype(int); rs=rs[rs.stop_id.isin(st.index)].sort_values(['route_id','seq'])
tt['m']=tt.depart.str[:2].astype(int)*60+tt.depart.str[2:].astype(int)
dep_all=tt.groupby('route_id').size(); dep_day=tt[(tt.m>=390)&(tt.m<1230)].groupby('route_id').size()
r['dep']=r.route_id.map(dep_all).fillna(0).astype(int); r['depd']=r.route_id.map(dep_day).fillna(0).astype(int)
seqs={k:g.stop_id.tolist() for k,g in rs.groupby('route_id')}
main=r[(r['sub']=='0')&(r.depd>=3)&(r.route_id.map(lambda i:len(seqs.get(i,[]))>=5))].copy()
print('main variants',len(main),'route_no',main.route_no.nunique(),'departures',main.dep.sum(),'of',r.dep.sum())
LAT0=35.83; KX=111320*np.cos(np.radians(LAT0)); KY=110950
def xy(lon,lat): return (np.asarray(lon)-127.12)*KX,(np.asarray(lat)-LAT0)*KY
used=sorted({s for i in main.route_id for s in seqs[i]}); sidx={s:i for i,s in enumerate(used)}
S=st.loc[used]; SX,SY=xy(S.lon.values,S.lat.values); NS=len(used); print('stops used',NS)
# 형상: 노선별 폴리라인 -> 정류장 쌍 구간으로 자르기
gj=json.load(open(P+'route_shapes.geojson')); shp={f['properties']['route_id']:np.array(f['geometry']['coordinates']) for f in gj['features']}
def simplify(pts,tol):
    if len(pts)<3: return pts
    keep=np.zeros(len(pts),bool); keep[0]=keep[-1]=True; stack=[(0,len(pts)-1)]
    while stack:
        a,b=stack.pop()
        if b<=a+1: continue
        p=pts[a+1:b]; d=pts[b]-pts[a]; n=np.hypot(*d)
        dist=np.hypot(*(p-pts[a]).T) if n==0 else np.abs(d[0]*(p[:,1]-pts[a,1])-d[1]*(p[:,0]-pts[a,0]))/n
        k=dist.argmax()
        if dist[k]>tol: keep[a+1+k]=True; stack+=[(a,a+1+k),(a+1+k,b)]
    return pts[keep]
egeo={}; elen={}; nomap=0
for rid in main.route_id:
    sq=seqs[rid]; ids=[sidx[s] for s in sq]
    if rid not in shp or len(shp[rid])<2: continue
    vx,vy=xy(shp[rid][:,0],shp[rid][:,1]); V=np.c_[vx,vy]
    sl=np.hypot(*np.diff(V,axis=0).T); n=np.maximum(1,np.ceil(sl/25).astype(int))
    V=np.vstack([V[i]+(V[i+1]-V[i])*np.arange(n[i])[:,None]/n[i] for i in range(len(sl))]+[V[-1:]]); prev=0; vi=[]
    for k in ids:
        d=np.hypot(V[prev:,0]-SX[k],V[prev:,1]-SY[k]); c=np.where(d<60)[0]
        if len(c):
            j=c[0]; e=j
            while e+1<len(d) and d[e+1]<60 and e-j<25: e+=1
            j=j+int(d[j:e+1].argmin())
        else: j=int(d.argmin())
        if d[j]>150: nomap+=1
        prev=prev+j; vi.append(prev)
    for a,b,i,j in zip(ids[:-1],ids[1:],vi[:-1],vi[1:]):
        if a==b or (a,b) in egeo: continue
        seg=np.vstack([[SX[a],SY[a]],V[i:j+1],[SX[b],SY[b]]]) if j>=i else np.array([[SX[a],SY[a]],[SX[b],SY[b]]])
        L=np.hypot(*np.diff(seg,axis=0).T).sum(); direct=np.hypot(SX[a]-SX[b],SY[a]-SY[b])
        if L>max(6*direct,direct+1500): seg=np.array([[SX[a],SY[a]],[SX[b],SY[b]]]); L=direct*1.3
        egeo[(a,b)]=simplify(seg,6.0); elen[(a,b)]=max(L,30.0)
for rid in main.route_id:
    ids=[sidx[s] for s in seqs[rid]]
    for a,b in zip(ids[:-1],ids[1:]):
        if a!=b and (a,b) not in egeo:
            egeo[(a,b)]=np.array([[SX[a],SY[a]],[SX[b],SY[b]]]); elen[(a,b)]=max(30.0,1.3*np.hypot(SX[a]-SX[b],SY[a]-SY[b]))
print('edges',len(egeo),'stop-vertex far',nomap,'pts',sum(len(v) for v in egeo.values()))
# 노선 정의 (방향별)
routes=[]
for _,x in main.iterrows():
    ids=[sidx[s] for s in seqs[x.route_id]]; ids=[a for i,a in enumerate(ids) if i==0 or a!=ids[i-1]]
    h=float(np.clip(840.0/x.depd,4,240)); km=sum(elen[e] for e in zip(ids[:-1],ids[1:]))/1000
    routes.append(dict(rid=x.route_id,no=x.route_no,var=x.variant,dir=x.direction,start=x.start,end=x.end,stops=ids,h=h,dep=int(x.depd),km=km))
print('bus-km/day (06:30-20:30)',round(sum(q['dep']*q['km'] for q in routes)))
# 간선축: 경유지 사이를 실제 버스 구간 그래프의 최단경로로 연결
G=nx.DiGraph()
for (a,b),L in elen.items(): G.add_edge(a,b,w=L)
names=S.name.values
def cand(lat,lon,rad=260):
    x,y=xy(lon,lat); d=np.hypot(SX-x,SY-y); return [int(i) for i in np.where(d<rad)[0]]
def trunk(wps):
    C=[cand(*w) for w in wps]; assert all(C),[w for w,c in zip(wps,C) if not c]
    best={c:(0,[c]) for c in C[0]}
    for nxt in C[1:]:
        nb={}
        for c,(d0,p0) in best.items():
            dist,paths=nx.single_source_dijkstra(G,c,weight='w')
            for n in nxt:
                if n in dist and (n not in nb or d0+dist[n]<nb[n][0]): nb[n]=(d0+dist[n],p0+paths[n][1:])
        best=nb
    d,p=min(best.values()); return p,d
GIRIN=[(35.8677,127.0711),(35.8512,127.1095),(35.8457,127.1214),(35.8331,127.1373),(35.8231,127.1497),(35.8136,127.1568)]
def byname(n):
    i=[k for k,x in enumerate(names) if x==n]; assert i,n; return SX[i].mean(),SY[i].mean()
def corridor(nms,rad=170,endrad=320):
    Pm=np.array([byname(n) for n in nms]); ok=[]
    for k in range(NS):
        p=np.array([SX[k],SY[k]]); a=Pm[:-1]; b=Pm[1:]; ab=b-a; t=np.clip(((p-a)*ab).sum(1)/(ab**2).sum(1),0,1)
        if np.hypot(*(a+t[:,None]*ab-p).T).min()<rad: ok.append(k)
    H=G.subgraph(ok); out=[]
    for A,B in ((Pm[0],Pm[-1]),(Pm[-1],Pm[0])):
        ca=[k for k in ok if np.hypot(SX[k]-A[0],SY[k]-A[1])<endrad]; cb=[k for k in ok if np.hypot(SX[k]-B[0],SY[k]-B[1])<endrad]; best=None
        for c in ca:
            dist,paths=nx.single_source_dijkstra(H,c,weight='w')
            for n in cb:
                if n in dist and (best is None or dist[n]<best[0]): best=(dist[n],paths[n])
        out.append(best)
    return out
TR=[]
for dr,ww in (('1',GIRIN),('2',GIRIN[::-1])):
    p,d=trunk(ww); TR.append(dict(no='기린대로 간선',dir=dr,stops=p,km=d/1000))
BK=['전주역첫마중길','사대부고사거리','전북대정문.덕진소방서','종합경기장','서신유창아파트','백제대로중산공원','근영여고','한마음병원.전주병원','백제대로효자광장','효자광진공작아파트','삼천신일아파트','꽃밭정이네거리']
for dr,bp in zip('12',corridor(BK)):
    assert bp,'백제대로 경로 없음'; TR.append(dict(no='백제대로 간선',dir=dr,stops=bp[1],km=bp[0]/1000))
for t in TR: print(t['no'],t['dir'],len(t['stops']),round(t['km'],1),'km',' > '.join(names[i] for i in t['stops']))
pickle.dump(dict(used=used,names=list(names),lat=S.lat.values,lon=S.lon.values,SX=SX,SY=SY,egeo=egeo,elen=elen,routes=routes,trunks=TR),open('../work/net.pkl','wb'))
