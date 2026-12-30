# 페이지용 데이터(data.js)와 요약 지표 저장
import numpy as np, pickle, json, sys
import ga as M
N,Dm=M.N,M.Dm; R=pickle.load(open('../work/ga.pkl','rb')); hist=R['hist']; best=hist[-1]['ch']
cur=M.evaluate(M.ZERO,current=True); new=M.evaluate(best)
dc=M.detail(M.ZERO,current=True); dn=M.detail(best); Ts=M.Ts
def agg(d,e):
    t=d['time']; return dict(time=float((Ts*t).sum()),wait=float((Ts*d['wait']).sum()),direct=float(Ts[d['board']<=1].sum()),transfers=float((Ts*np.maximum(d['board']-1,0)).sum()),
        score=e['score'],gc=e['gc'],off=e['off'],on=e['on'],nroute=e['nroute'],buskm=e['buskm'],netkm=e['netkm'],unserved=e['un'])
sc,sn=agg(dc,cur),agg(dn,new); df=dn['time']-dc['time']
cmp_=dict(faster=float(Ts[df<-1].sum()),slower=float(Ts[df>1].sum()),same=float(Ts[np.abs(df)<=1].sum()),slower5=float(Ts[df>5].sum()),faster5=float(Ts[df<-5].sum()))
print('cur',sc);print('new',sn);print(cmp_)
LAT0=35.83; KX=111320*np.cos(np.radians(LAT0)); KY=110950
def ll(p): return [round(127.12+p[0]/KX,5),round(LAT0+p[1]/KY,5)]
edges={}
for (a,b),g in N['egeo'].items():
    pts=[ll(p) for p in g]; flat=[int(round(pts[0][0]*1e5)),int(round(pts[0][1]*1e5))]
    for p,q in zip(pts[:-1],pts[1:]): flat+=[int(round((q[0]-p[0])*1e5)),int(round((q[1]-p[1])*1e5))]
    edges[f'{a},{b}']=flat
O=Dm['O']; zone=Dm['zone']; nz=np.bincount(zone)
stops=[[N['names'][i],round(float(N['lat'][i]),5),round(float(N['lon'][i]),5),int(round(O[zone[i]]/nz[zone[i]]*1e6)),int(zone[i]),int(Dm['seen'][zone[i]])] for i in range(len(N['names']))]
opts=[dict(g=int(o[0]),m=int(o[1]),s=[int(x) for x in o[2]],h=round(float(o[3]),1)) for o in M.OPT]
dirs={}
for q in N['routes']: dirs[(q['no'],q['var'],tuple(q['stops']))]=(q['start'],q['end'])
for o,oo in zip(opts,M.OPT):
    k=M.GK[oo[0]]; se=dirs.get((k[0],k[1],tuple(oo[2])))
    if se: o['se']=list(se)
groups=[dict(no=k[0]+('' if k[1]=='0' else '('+k[1]+')'),canT=bool(M.canT[i])) for i,k in enumerate(M.GK)]
trunks=[dict(no=t['no'],dir=t['dir'],s=[int(x) for x in t['stops']]) for t in N['trunks']]
gens=[]
for h in hist:
    ch=h['ch']; m=np.where(M.canT,ch[:M.NG],np.where(ch[:M.NG]==1,0,ch[:M.NG]))
    gens.append(dict(gen=h['gen'],score=round(h['score'],2),gc=round(h['gc'],2),off=round(h['off'],2),nroute=h['nroute'],mode=''.join(map(str,m))))
newh={int(i):round(float(x),1) for i,x in zip(dn['sel'],dn['h'])}
lm=[]
for nm,key in [('전주역','전주역첫마중길'),('전북대','전북대학교.덕진성당앞'),('종합경기장','종합경기장'),('전주시청','전주시청.노송동시외버스정류소'),('한옥마을','전동성당.한옥마을'),('평화동','평화동종점'),('송천동','송천동종점'),('호남제일문','호남제일문'),('전북도청','효자로전북도청'),('전주대','전주대학교'),('꽃밭정이','꽃밭정이네거리'),('혁신도시','농촌진흥청동문'),('모래내시장','모래내시장'),('에코시티','에코시티종점')]:
    i=[k for k,x in enumerate(N['names']) if x==key]
    if i: lm.append([nm,round(float(N['lat'][i[0]]),5),round(float(N['lon'][i[0]]),5)])
D=dict(stops=stops,edges=edges,opts=opts,groups=groups,trunks=trunks,gens=gens,newH=newh,trunkH=[float(x) for x in dn['trk']],
  stats=dict(cur=sc,new=sn,cmp=cmp_),ml=Dm['ml'],imp=Dm['imp'][:6],od=dict(beta=Dm['beta'],chk=list(Dm['chk'][Dm['beta']]),linked=Dm['linked']),lm=lm,
  params=dict(speed=20,walk=4.8,detour=1.3,pen=10,wcap=20,span=14,budget=round(M.BUDGET),nsrc=int(len(M.SRC)),nz=int(M.NZ),pop=int(sys.argv[1]) if len(sys.argv)>1 else 64))
s='window.D='+json.dumps(D,ensure_ascii=False,separators=(',',':'))+';'
open('../site/data.js','w',encoding='utf8').write(s); print('data.js',len(s.encode())//1024,'KB')
json.dump(dict(stats=D['stats'],ml=D['ml'],od=D['od'],params=D['params'],gens=[{k:v for k,v in g.items() if k!='mode'} for g in gens]),open('../docs/model_metrics.json','w'),ensure_ascii=False,indent=1)
