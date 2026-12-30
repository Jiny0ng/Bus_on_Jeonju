# 신설 노선 후보: 추정 이동 가운데 지금 가장 손해가 큰 곳들을 실제 버스가 다니는 도로로 잇는다
import numpy as np,networkx as nx,pickle,ga as M
N=M.N; z=M.zone; r=np.load('../work/C_r_cur_23.2_15.npy'); c=r[3]; D=M.Dz
ideal=D*1.3*3/1000+15+2*2; loss=M.Ts*np.clip(c-ideal,0,40); L=np.zeros((M.NZ,M.NZ)); L[M.SRC]=loss; L=(L+L.T)/2; u=L.sum(1)
G=nx.DiGraph(); u95=np.quantile(u[u>0],.95)
for q in N['routes']:
    for a,b in zip(q['stops'][:-1],q['stops'][1:]):
        if a!=b: G.add_edge(a,b,w=M.elen[(a,b)]*(1-.45*min(1,(u[z[a]]+u[z[b]])/2/u95))*(1.25 if M.onB[a] and M.onB[b] else 1))
XY=np.c_[M.SX,M.SY]; Z=np.c_[M.ZX,M.ZY]
# 시내(이용이 있는 곳) 앵커: 탐욕적으로 손해가 큰 곳부터 900m 간격
def near(k,R): return np.where(np.hypot(*(Z-Z[k]).T)<R)[0]
s=np.array([u[near(k,500)].sum() for k in range(M.NZ)]); A=[]; 
for k in np.argsort(-s):
    if all(np.hypot(*(Z[k]-Z[a]))>1300 for a in A): A.append(k)
    if len(A)==26: break
stops=lambda k:[i for i in np.where(np.hypot(*(XY-Z[k]).T)<350)[0] if i in G]
def path(a,b):
    S=stops(a);E=set(stops(b)); 
    if not S or not E: return None
    d,p=nx.multi_source_dijkstra(G,set(S),weight='w'); e=[x for x in E if x in d]
    return p[min(e,key=d.get)] if e else None
def value(p):
    zs=[];[zs.append(z[x]) for x in p if not zs or zs[-1]!=z[x]]; return np.triu(L[np.ix_(zs,zs)],1).sum()
C=[]; MAIN=__name__=="__main__"
for i,a in enumerate(A if MAIN else []):
    for b in A[i+1:]:
        dd=np.hypot(*(Z[a]-Z[b]))/1000
        if not 3.5<dd<13: continue
        p,q=path(a,b),path(b,a)
        if not p or not q or len(p)<8 or len(q)<8: continue
        k1,k2=M.km(p),M.km(q)
        if max(k1,k2)>1.9*dd or max(k1,k2)>17 or max(k1,k2)>1.4*min(k1,k2): continue
        C.append(dict(a=a,b=b,p=[int(x) for x in p],q=[int(x) for x in q],km=(k1+k2)/2,val=value(p)+value(q)))
if MAIN: print('anchors',[N['names'][stops(a)[0]] for a in A],'pairs',len(C))
C.sort(key=lambda x:-x['val']/(x['km']+3)); out=[]
for x in C:
    s=set(zip(x['p'][:-1],x['p'][1:]))
    if all(len(s&set(zip(y['p'][:-1],y['p'][1:])))<.6*len(s) and len(s&set(zip(y['q'][:-1],y['q'][1:])))<.6*len(s) for y in out): out.append(x)
    if len(out)==44: break
for i,x in enumerate(out):
    nm=N['names']; x['no']=f'N{i+1}'; print(x['no'],nm[x['p'][0]],'->',nm[x['p'][-1]],round(x['km'],1),len(x['p']),round(x['val'],3))
if MAIN: pickle.dump(out,open('../work/cand.pkl','wb')); pickle.dump(dict(L=L,u=u),open('../work/loss.pkl','wb'))
