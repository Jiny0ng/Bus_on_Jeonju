# 정류장 묶음(존), 이용 비중, LightGBM 보완, 중력모형 OD
import pandas as pd, numpy as np, pickle, warnings; warnings.filterwarnings('ignore')
from scipy.spatial import cKDTree
from scipy.stats import spearmanr
import lightgbm as lgb
from sklearn.linear_model import PoissonRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import KFold
P='../data/processed/'
N=pickle.load(open('../work/net.pkl','rb')); SX,SY=N['SX'],N['SY']; NS=len(SX); names=N['names']; sidx={s:i for i,s in enumerate(N['used'])}
# 존: 150m 안의 정류장을 하나로
par=list(range(NS))
def find(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for a,b in cKDTree(np.c_[SX,SY]).query_pairs(150): par[find(a)]=find(b)
root=np.array([find(i) for i in range(NS)]); zid={r:i for i,r in enumerate(sorted(set(root)))}; zone=np.array([zid[r] for r in root]); NZ=len(zid)
ZX=np.bincount(zone,SX)/np.bincount(zone); ZY=np.bincount(zone,SY)/np.bincount(zone)
u=pd.read_csv(P+'stop_usage_2025.csv',dtype={'candidate_stop_ids':str})
obs=np.zeros(NZ); seen=np.zeros(NZ,bool); linked=0
for w,c in zip(u.avg_board,u.candidate_stop_ids):
    ids=[sidx[x] for x in str(c).split('|') if x in sidx]
    if not ids: continue
    linked+=w
    for i in ids: obs[zone[i]]+=w/len(ids); seen[zone[i]]=True
tot=u.avg_board.sum(); print('zones',NZ,'observed',seen.sum(),'linked boardings %.1f%%'%(100*linked/tot))
# 특성
dep=np.zeros(NZ); nr=[set() for _ in range(NZ)]
for q in N['routes']:
    for s in set(q['stops']): dep[zone[s]]+=q['dep']; nr[zone[s]].add(q['no'])
tr=sorted({s for t in N['trunks'] for s in t['stops']}); tk=cKDTree(np.c_[SX[tr],SY[tr]]); zk=cKDTree(np.c_[ZX,ZY])
cx,cy=(127.1436-127.12)*111320*np.cos(np.radians(35.83)),(35.8185-35.83)*110950
zn=[' '.join(names[i] for i in np.where(zone==z)[0]) for z in range(NZ)]
kw={'univ':'대학|전북대|전주대|비전대|우석대','school':'초교|중학|고등|여고|공고|초등|학교','hosp':'병원|의원','market':'시장|마트|백화점','term':'터미널|전주역|정류소','apt':'아파트|단지|맨션|빌|타운','end':'종점|회차'}
F=pd.DataFrame(dict(x=ZX,y=ZY,dcen=np.hypot(ZX-cx,ZY-cy),dtrunk=tk.query(np.c_[ZX,ZY])[0],dep=dep,nroute=[len(s) for s in nr],
    n500=[len(v)-1 for v in zk.query_ball_point(np.c_[ZX,ZY],500)],n1k=[len(v)-1 for v in zk.query_ball_point(np.c_[ZX,ZY],1000)]))
for k,p in kw.items(): F[k]=pd.Series(zn).str.contains(p).astype(int).values
X=F[seen].values; y=obs[seen]; yl=np.log1p(y)
def cv(make,log):
    pr=np.zeros(len(y))
    for a,b in KFold(5,shuffle=True,random_state=0).split(X):
        m=make().fit(X[a],yl[a] if log else y[a]); p=m.predict(X[b]); pr[b]=np.expm1(p) if log else p
    pr=np.clip(pr,0,None); return dict(spearman=round(float(spearmanr(pr,y)[0]),3),mae=round(float(np.abs(pr-y).mean()),1),r2_log=round(float(1-((np.log1p(pr)-yl)**2).sum()/((yl-yl.mean())**2).sum()),3))
mk=lambda: lgb.LGBMRegressor(n_estimators=300,learning_rate=0.03,num_leaves=15,min_child_samples=10,subsample=0.8,subsample_freq=1,colsample_bytree=0.8,verbose=-1,random_state=0)
res=dict(lgbm=cv(mk,True),poisson=cv(lambda:make_pipeline(StandardScaler(),PoissonRegressor(alpha=1.0,max_iter=500)),False),mean=dict(mae=round(float(np.abs(y-y.mean()).mean()),1)),n_train=int(seen.sum()))
print(res)
m=mk().fit(X,yl); imp=sorted(zip(F.columns,m.feature_importances_),key=lambda t:-t[1]); print(imp[:8])
pred=np.expm1(m.predict(F.values)).clip(0); fill=np.where(seen,0,pred); fill*= (tot-linked)/fill.sum()   # 연결 안 된 10%를 예측 비율대로 배분
O=obs+fill; O/=O.sum(); print('filled zones',int((~seen).sum()),'share %.1f%%'%(100*fill.sum()/ (linked+fill.sum())))
# 중력모형
D=np.hypot(ZX[:,None]-ZX[None],ZY[:,None]-ZY[None])/1000
import os
# 2023년 교통카드 분석 상위 19쌍(검증용)은 저장소에 넣지 않았다. 파일이 없으면 검증을 건너뛴다.
od=pd.read_csv(P+'od_top19_2023.csv',dtype=str) if os.path.exists(P+'od_top19_2023.csv') else pd.DataFrame(dict(board_stop_id=[],alight_stop_id=[],count=[])); pairs=[(zone[sidx[a]],zone[sidx[b]],float(c)) for a,b,c in zip(od.board_stop_id,od.alight_stop_id,od['count']) if a in sidx and b in sidx]
chk={}
for beta in (2,3,4,6):
    T=O[:,None]*O[None]*np.exp(-D/beta)*(D>=0.5); T/=T.sum(); v=np.sort(T[T>0])[::-1]
    rk=[int((v>T[a,b]).sum()) for a,b,_ in pairs]; chk[beta]=(int(np.median(rk)) if rk else -1,sum(k<len(v)*0.01 for k in rk),len(pairs),len(v))
print('top19 check beta:(median rank, n in top1%, n, pairs)',chk)
BETA=3; T=O[:,None]*O[None]*np.exp(-D/BETA)*(D>=0.5); T/=T.sum()
pickle.dump(dict(zone=zone,ZX=ZX,ZY=ZY,O=O,T=T,seen=seen,ml=res,imp=[(a,int(b)) for a,b in imp],chk=chk,beta=BETA,linked=float(linked/tot),pred=pred,obs=obs),open('../work/demand.pkl','wb'))
