# 유전 알고리즘으로 지간선 개편안 탐색. 버스-km 총량은 현재와 같게 고정
import numpy as np, pickle, sys, time
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from multiprocessing import Pool
N=pickle.load(open('../work/net_b2.pkl','rb')); Dm=pickle.load(open('../work/demand_b2.pkl','rb'))
SX,SY,elen=N['SX'],N['SY'],N['elen']; NS=len(SX); zone=Dm['zone']; NZ=len(Dm['O']); ZX,ZY,T=Dm['ZX'],Dm['ZY'],Dm['T']
WALK=1.3/80; RIDE=3.0/1000; PEN=10.0; WCAP=20.0; SPAN=840.0
tz=set(zone[s] for t in N['trunk_pieces'] for s in t); onT=np.array([zone[s] in tz for s in range(NS)])
# 그룹(노선번호+계통)과 선택지
bz_=set(zone[s] for t in N['trunk_full'] for s in t); onB=np.array([zone[s] in bz_ for s in range(NS)])
groups={}
for q in N['routes']: groups.setdefault((q['no'],q['var']),[]).append(q)
GK=sorted(groups); NG=len(GK)
def pieces(stops):
    f=onT[stops]; runs=[]; i=0
    while i<len(stops):
        if f[i]:
            j=i
            while j+1<len(stops) and f[j+1]: j+=1
            if j-i+1>=4: runs.append((i,j))
            i=j+1
        else: i+=1
    if not runs: return None
    out=[]; a=0
    for i,j in runs:
        out.append(stops[a:i+2]); a=j-1
    out.append(stops[a:]); return [p for p in out if len(p)>=4]
OPT=[]  # (group, mode, stops, base_h, km)
canT=np.zeros(NG,bool)
def km(st): return sum(elen[e] for e in zip(st[:-1],st[1:]) if e[0]!=e[1])/1000
for g,k in enumerate(GK):
    for q in groups[k]:
        OPT.append((g,0,q['stops'],q['h'],q['km']))
        p=pieces(q['stops'])
        if p is not None:
            canT[g]=True
            for s in p: OPT.append((g,1,s,q['h'],km(s)))
import os
NG0=NG
if True:
    for c in pickle.load(open('../work/'+os.environ.get('CAND','cand_use.pkl'),'rb')):
        GK.append((c['no'],'0'))
        for st in(c['p'],c['q']): OPT.append((NG,3,st,15.0,km(st)))
        NG+=1
    canT=np.r_[canT,np.zeros(NG-NG0,bool)]
TRK=[(t['stops'],t['km']) for t in N['trunks']]
BUDGET=sum(q['dep']*q['km'] for q in N['routes'])
# 노드: 정류장, 존, 노선-정류장
base=NS+NZ; ob=[]
for o in OPT: ob.append(base); base+=len(o[2])
tb=[]
for s,_ in TRK: tb.append(base); base+=len(s)
NN=base
def redges(stops,b):
    n=len(stops); st=np.array(stops); i=np.arange(n-1)
    w=np.array([elen.get((stops[k],stops[k+1]),30.0)*RIDE for k in range(n-1)])
    return (b+i,b+i+1,w),(st[:-1],b+i),(b+1+i,st[1:])
OE=[redges(o[2],b) for o,b in zip(OPT,ob)]; TE=[redges(s,b) for (s,_),b in zip(TRK,tb)]
kt=cKDTree(np.c_[SX,SY]); pr=kt.query_pairs(250,output_type='ndarray'); dw=np.hypot(SX[pr[:,0]]-SX[pr[:,1]],SY[pr[:,0]]-SY[pr[:,1]])*WALK
zs=np.arange(NS); dz=np.hypot(SX-ZX[zone],SY-ZY[zone])*WALK
# 정적 간선: (출발, 도착, 일반화비용, 실제시간)
SR=np.concatenate([pr[:,0],pr[:,1],zs,NS+zone]); SC=np.concatenate([pr[:,1],pr[:,0],NS+zone,zs]); SA=np.concatenate([dw,dw,dz,dz])+0.01; SW=SA*2
# 수요: 상위 출발 존
Oz=T.sum(1); order=np.argsort(-Oz); cum=np.cumsum(Oz[order]); SRC=order[:int(np.searchsorted(cum,0.92))+1]; Ts=T[SRC]; Ts=Ts/Ts.sum()
Dz=np.hypot(ZX[SRC][:,None]-ZX[None],ZY[SRC][:,None]-ZY[None]); WK=Dz*WALK
# 겹침 계산용 구간 색인
eid={}; 
def eids(stops): return np.array([eid.setdefault(e,len(eid)) for e in zip(stops[:-1],stops[1:]) if e[0]!=e[1]],int)
OEI=[np.unique(eids(o[2])) for o in OPT]; TEI=[eids(s) for s,_ in TRK]
EL=np.zeros(len(eid)); ET=np.zeros(len(eid),bool)
for e,i in eid.items(): EL[i]=elen[e]/1000; ET[i]=onT[e[0]] and onT[e[1]]
OG=np.array([o[0] for o in OPT]); OM=np.array([o[1] for o in OPT]); OH=np.array([o[3] for o in OPT]); OK=np.array([o[4] for o in OPT])
zstops=[np.where(zone==z)[0] for z in range(NZ)]; znear=cKDTree(np.c_[ZX,ZY]).query_ball_point(np.c_[ZX,ZY],400)
FL=np.array([0.5,0.75,1.0,1.5,2.0]); TH=np.array([4,5,6,8,10.0])
def decode(ch,current=False):
    mode,fl,th=ch[:NG],ch[NG:2*NG],ch[2*NG:]
    if current: sel=np.where(OM==0)[0]; f=np.ones(len(sel)); s=1.0; trk=[]
    else:
        m=np.where(canT,mode,np.where(mode==1,0,mode)); m[NG0:]=np.where(mode[NG0:]==0,3,2); sel=np.where(OM==m[OG])[0]; f=FL[fl[OG[sel]]]
        tk=np.array([7.5,7.5,TH[th[1]],TH[th[1]]]); tkm=sum(k*SPAN/h for (_,k),h in zip(TRK,tk))
        need=(OK[sel]*SPAN*f/OH[sel]).sum(); s=min(3.0,(BUDGET-tkm)/max(need,1e-9)); trk=list(tk)
    h=np.clip(OH[sel]/(f*s),4,240); return sel,h,trk
def graph(sel,h,trk,actual=False):
    R=[SR];C=[SC];W=[SW];A=[SA];B=[np.zeros(len(SR))]
    for E,hh in [(OE[i],x) for i,x in zip(sel,h)]+[(TE[i],x) for i,x in enumerate(trk)]:
        (r1,c1,w1),(r2,c2),(r3,c3)=E; wt=min(hh/2,WCAP); n=len(r2)
        R+=[r1,r2,r3];C+=[c1,c2,c3];W+=[w1,np.full(n,2*wt+PEN),np.full(n,0.01)];A+=[w1,np.full(n,wt),np.full(n,0.01)];B+=[np.zeros(n),np.ones(n),np.zeros(n)]
    R=np.concatenate(R);C=np.concatenate(C)
    g=csr_matrix((np.concatenate(W),(R,C)),shape=(NN,NN))
    if not actual: return g
    return g,csr_matrix((np.concatenate(A),(R,C)),shape=(NN,NN)),csr_matrix((np.concatenate(B),(R,C)),shape=(NN,NN))
def overlap(sel,trk):
    cnt=np.zeros(len(eid)); seen=set()
    for i in sel:
        k=(OG[i]); 
    gcount={}
    for i in sel: gcount.setdefault(OG[i],[]).append(OEI[i])
    for g,l in gcount.items(): cnt[np.unique(np.concatenate(l))]+=1
    for i in range(0,len(trk),2): cnt[np.unique(np.concatenate([TEI[i],TEI[i+1]]))]+=1
    used=cnt>0; off=used&~ET; on=used&ET
    return dict(excess=float((np.maximum(cnt-1,0)*EL)[off].sum()),off=float((cnt*EL)[off].sum()/max(EL[off].sum(),1e-9)),on=float((cnt*EL)[on].sum()/max(EL[on].sum(),1e-9)),netkm=float(EL[used].sum()))
def unserved(sel,trk):
    sv=np.zeros(NS,bool)
    for i in sel: sv[OPT[i][2]]=True
    for i in range(len(trk)): sv[TRK[i][0]]=True
    zsv=np.array([sv[z].any() for z in zstops]); ok=np.array([zsv[n].any() for n in znear]); return float(Dm['O'][~ok].sum())
EX0=None
def evaluate(ch,current=False,full=False):
    sel,h,trk=decode(ch,current); g=graph(sel,h,trk)
    d=dijkstra(g,indices=NS+SRC)[:,NS:NS+NZ]-PEN; c=np.minimum(d,2*WK); gc=float((Ts*c).sum())
    ov=overlap(sel,trk); un=unserved(sel,trk); score=gc+3.0*ov['excess']/EX0+300*un
    busk=float((OK[sel]*SPAN/h).sum()+sum(k*SPAN/x for (_,k),x in zip(TRK,trk)))
    return dict(score=score,gc=gc,un=un,buskm=busk,nroute=len(set(OG[sel])),**ov)
def detail(ch,current=False):
    sel,h,trk=decode(ch,current); g,A,B=graph(sel,h,trk,True); d,pred=dijkstra(g,indices=NS+SRC,return_predecessors=True)
    tm=np.zeros((len(SRC),NZ)); bd=np.zeros((len(SRC),NZ)); wt=np.zeros((len(SRC),NZ)); idx=np.arange(NN)
    for k in range(len(SRC)):
        p=pred[k].copy(); bad=p<0; p[bad]=idx[bad]; a=np.asarray(A[p,idx]).ravel(); b=np.asarray(B[p,idx]).ravel(); w=a*b; a[bad]=0;b[bad]=0;w[bad]=0
        for _ in range(11):
            a=a+a[p]; b=b+b[p]; w=w+w[p]; p=p[p]
        tm[k]=a[NS:NS+NZ]; bd[k]=b[NS:NS+NZ]; wt[k]=w[NS:NS+NZ]
    c=d[:,NS:NS+NZ]-PEN; walk=(2*WK<c)|~np.isfinite(c); tm=np.where(walk,WK,tm); bd=np.where(walk,0,bd); wt=np.where(walk,0,wt)
    return dict(time=tm,board=bd,wait=wt,sel=sel,h=h,trk=trk)
ZERO=np.concatenate([np.zeros(NG0,int),np.full(NG-NG0,2),np.full(NG,2),np.array([3,3])])
EX0=overlap(np.where(OM==0)[0],[])['excess']
def fit(ch): return evaluate(ch)['score']
if __name__=='__main__':
    t=time.time(); cur=evaluate(ZERO,current=True); print('current',cur,round(time.time()-t,2),'s  src',len(SRC),'NN',NN,'groups',NG,'canT',int(canT.sum()),'budget',round(BUDGET)); sys.stdout.flush()
    print('keep+trunk',evaluate(ZERO)); sys.stdout.flush()
    POP,GEN=int(sys.argv[1]),int(sys.argv[2]); rng=np.random.default_rng(7)
    def rand(pt,pr_):
        m=rng.choice(3,NG,p=[1-pt-pr_,pt,pr_]); return np.concatenate([m,rng.integers(0,5,NG) if rng.random()<.7 else np.full(NG,2),rng.integers(0,5,2)])
    pop=[ZERO.copy()]+[rand(rng.uniform(0,.6),rng.uniform(0,.1)) for _ in range(POP-1)]
    hist=[]; pool=Pool(4)
    for gen in range(GEN+1):
        sc=np.array(pool.map(fit,pop)); o=np.argsort(sc); pop=[pop[i] for i in o]; sc=sc[o]
        e=evaluate(pop[0]); hist.append(dict(gen=gen,ch=pop[0].copy(),**e)); print(gen,round(sc[0],3),round(e['gc'],3),round(e['off'],2),e['nroute'],round(time.time()-t),'s'); sys.stdout.flush()
        pickle.dump(dict(hist=hist,cur=cur,GK=GK,canT=canT),open('../work/ga.pkl','wb'))
        if gen==GEN: break
        nxt=[p.copy() for p in pop[:4]]
        while len(nxt)<POP:
            a=pop[min(rng.integers(0,POP,3))]; b=pop[min(rng.integers(0,POP,3))]; c=np.where(rng.random(len(a))<.5,a,b)
            mu=rng.random(len(c))<2.5/NG; c[:NG]=np.where(mu[:NG],rng.integers(0,3,NG),c[:NG]); c[NG:2*NG]=np.where(mu[NG:2*NG],np.clip(c[NG:2*NG]+rng.choice([-1,1],NG),0,4),c[NG:2*NG])
            if rng.random()<.2: c[2*NG+rng.integers(0,2)]=rng.integers(0,5)
            nxt.append(c)
        pop=nxt
