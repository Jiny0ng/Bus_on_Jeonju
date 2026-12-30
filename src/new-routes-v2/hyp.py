# 최적전략(Spiess-Florian) 배정: 같은 정류장에서 갈 수 있는 노선 중 먼저 오는 버스를 탄다
import numpy as np, numba as nb, heapq, ga as M
NS,NZ,NN=M.NS,M.NZ,M.NN
@nb.njit(cache=True)
def solve(dests,NN,NS,NZ,ptr,src,cw,ca,fr,srcz):
    nd=len(dests); ns=len(srcz); U=np.full((nd,ns),1e9);TM=np.zeros((nd,ns));WT=np.zeros((nd,ns));BD=np.zeros((nd,ns));P0=np.zeros((nd,ns));P1=np.zeros((nd,ns))
    for k in range(nd):
        u=np.full(NN,1e9);t=np.zeros(NN);w=np.zeros(NN);b=np.zeros(NN);p0=np.zeros(NN);p1=np.zeros(NN);f=np.zeros(NN)
        done=np.zeros(len(src),nb.boolean); r=NS+dests[k]; u[r]=0;p0[r]=1
        h=[(0.0,r)]
        # 노드 단위 힙: u_j+c 최소 순서로 링크 처리
        hl=[(0.0,-1,0.0)]; hl.pop()
        for e in range(ptr[r],ptr[r+1]): heapq.heappush(hl,(cw[e],e,0.0))
        dst=r
        while len(hl):
            key,e,uj=heapq.heappop(hl)
            if done[e]: continue
            # e의 도착 노드
            j=np.searchsorted(ptr,e,side='right')-1
            if uj!=u[j]: continue
            done[e]=True; i=src[e]
            if i==r or key>=u[i]: continue
            if fr[e]==0:
                u[i]=key;t[i]=t[j]+ca[e];w[i]=w[j];b[i]=b[j];p0[i]=p0[j];p1[i]=p1[j];f[i]=0
            else:
                fe=fr[e]; F=f[i]
                if F==0:
                    nu=key+1.0/fe   # 가중치 2 x 배차/2
                    if nu>=u[i]: continue
                    u[i]=nu;f[i]=fe;w[i]=w[j]+.5/fe;t[i]=t[j]+.5/fe;b[i]=b[j]+1;p0[i]=0;p1[i]=p0[j]
                else:
                    G=F+fe; a=F/G; c=fe/G
                    u[i]=a*u[i]+c*key; t[i]=a*t[i]+c*t[j]; w[i]=a*w[i]+c*w[j]; b[i]=a*b[i]+c*(b[j]+1); p1[i]=a*p1[i]+c*p0[j]; f[i]=G
            for q in range(ptr[i],ptr[i+1]):
                if not done[q]: heapq.heappush(hl,(u[i]+cw[q],q,u[i]))
        for s in range(ns):
            z=NS+srcz[s]; U[k,s]=u[z];TM[k,s]=t[z];WT[k,s]=w[z];BD[k,s]=b[z];P0[k,s]=p0[z];P1[k,s]=p1[z]
    return U,TM,WT,BD,P0,P1
def build(sel,h,trk,brt=None,pen=10.0,cap=True):
    """brt: 간선축 구간의 버스 속도(km/h). None이면 20"""
    k=1.0 if brt is None else 20.0/brt
    S=[M.SR];D=[M.SC];W=[M.SW];A=[M.SA];F=[np.zeros(len(M.SR))]
    for (E,st),hh in [((M.OE[i],M.OPT[i][2]),x) for i,x in zip(sel,h)]+[((M.TE[i],M.TRK[i][0]),x) for i,x in enumerate(trk)]:
        (r1,c1,w1),(r2,c2),(r3,c3)=E; st=np.array(st); w1=np.where(M.onB[st[:-1]]&M.onB[st[1:]],w1*k,w1); n=len(r2)
        hh=min(hh,40.0) if cap else hh
        S+=[r1,r2,r3];D+=[c1,c2,c3];W+=[w1,np.full(n,pen),np.full(n,.01)];A+=[w1,np.zeros(n),np.full(n,.01)];F+=[np.zeros(n),np.full(n,1/hh),np.zeros(n)]
    S,D,W,A,F=map(np.concatenate,(S,D,W,A,F)); o=np.argsort(D,kind='stable'); ptr=np.zeros(NN+1,np.int64); np.add.at(ptr,D+1,1); ptr=np.cumsum(ptr)
    return ptr,S[o].astype(np.int64),W[o].astype(float),A[o].astype(float),F[o].astype(float)
def run(sel,h,trk,dests=None,brt=None,pen=10.0,cap=True):
    dests=np.arange(NZ) if dests is None else dests
    g=build(sel,h,trk,brt,pen,cap); U,T,W,B,P0,P1=[x.T for x in solve(np.asarray(dests,np.int64),NN,NS,NZ,*g,M.SRC.astype(np.int64))]
    c=U-pen; wk=M.WK[:,dests]; walk=2*wk<c; c=np.minimum(c,2*wk)
    T=np.where(walk,wk,T);W=np.where(walk,0,W);B=np.where(walk,0,B);P=np.where(walk,1,P0+P1)
    return dict(c=c,time=T,wait=W,board=B,direct=P)
def summ(r,Ts):
    return dict(gc=(Ts*r['c']).sum(),time=(Ts*r['time']).sum(),wait=(Ts*r['wait']).sum(),direct=(Ts*r['direct']).sum(),transfers=(Ts*np.maximum(r['board']-1,0)).sum())
