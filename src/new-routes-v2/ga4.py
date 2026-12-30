# 유전 알고리즘 2차: 먼저 오는 버스를 타는 배정 + 직통 유지 + 크게 느려지는 승객 벌점
import numpy as np,json,time,pickle,sys,hyp as H,ga as M
from multiprocessing import Pool
_a=sys.argv if len(sys.argv)>5 else [0,1,60,15,2,"x"]; seed=int(_a[1]); LIM=float(_a[2]); PEN=float(_a[3]); NP=int(_a[4]); tag=_a[5]
rng=np.random.default_rng(100); col=M.Ts.sum(0); ds=np.sort(rng.choice(M.NZ,80,replace=False,p=col/col.sum()))
# 표본 도착지: 도착 존별 수요를 그대로 쓰고 전체 합이 1이 되게 맞춤
w=M.Ts[:,ds]; w=w/w.sum(0,keepdims=True)/len(ds)
sc,hc,_=M.decode(M.ZERO,True); C=H.run(sc,hc,[],ds,pen=PEN,brt=23.2); CD=(w*C['direct']).sum()
def ev(ch):
    sel,h,trk=M.decode(ch); r=H.run(sel,h,trk,ds,pen=PEN,brt=23.2); s=H.summ(r,w); ov=M.overlap(sel,trk); un=M.unserved(sel,trk)
    s5=float((w*np.clip(r['time']-C['time']-5,0,None)).sum()); sl=float(w[r['time']-C['time']>5].sum())
    tk=tkm(sel,h,trk); s['tk']=tk; s['score']=s['gc']+30*float(np.maximum(0,tk/TK0-CAPR).sum())+1.0*ov['excess']/M.EX0+300*un+60*max(0,CD+.0-s['direct'])+5*s5+30*sl; s.update(un=un,off=ov['off'],n=len(set(M.OG[sel])),s5=sl); return s
def f(ch): return ev(ch)['score']
import fin
CAPR=float(_a[6]) if len(_a)>6 else 0.92
def tkm(s,h,t):
    o=fin.corr(s,h,t); return np.array([o['기린_avg'],o['백제_avg']])
TK0=tkm(sc,hc,[])
_o=pickle.load(open('../work/gaC_s2.pkl','rb'))['best']; _n=len(_o)//2-1; X=M.NG-_n
PUB=np.concatenate([_o[:_n],np.full(X,2),_o[_n:2*_n],np.full(X,2),_o[2*_n:]])
if __name__=='__main__':
    rg=np.random.default_rng(seed); NG=M.NG; t=time.time(); print('cur',H.summ(C,w)); print('pub',ev(PUB)); print('zero',ev(M.ZERO),flush=True)
    def mut(c,q):
        c=c.copy(); m=rg.random(NG)<q/NG; c[:NG]=np.where(m,rg.choice(3,NG,p=[.5,.2,.3]),c[:NG]); m=rg.random(NG)<q/NG
        c[NG:2*NG]=np.where(m,np.clip(c[NG:2*NG]+rg.choice([-1,1],NG),0,4),c[NG:2*NG])
        if rg.random()<.15: c[2*NG+rg.integers(2)]=rg.integers(5)
        return c
    P=32; sd=lambda:np.concatenate([PUB[:M.NG0],np.where(rg.random(X)<rg.uniform(.15,.7),0,2),PUB[M.NG:]]); pop=[PUB,M.ZERO.copy(),sd(),sd(),sd()]+[mut(np.where(rg.random(2*NG+2)<rg.uniform(.7,1),sd(),M.ZERO),4) for _ in range(P-5)]; seen={}; hist=[]
    with Pool(NP) as pool:
        g=0
        while True:
            k=[c.tobytes() for c in pop]; todo=[c for c,x in zip(pop,k) if x not in seen]
            for c,v in zip(todo,pool.map(f,todo,chunksize=1)): seen[c.tobytes()]=v
            sc_=np.array([seen[x] for x in k]); o=np.argsort(sc_); pop=[pop[i] for i in o]; hist.append((sc_[o[0]],pop[0].copy()))
            pickle.dump(dict(hist=hist,best=pop[0]),open(f'../work/gaN_{tag}.pkl','wb'))
            if g%5==0: print(g,round(sc_[o[0]],3),round(time.time()-t),flush=True)
            if time.time()-t>LIM: break
            g+=1; n=pop[:4]
            while len(n)<P:
                a=pop[min(rg.integers(0,P,3))]; b=pop[min(rg.integers(0,P,3))]; n.append(mut(np.where(rg.random(len(a))<.5,a,b),2.5))
            pop=n
    print('best',ev(pop[0])); pickle.dump(dict(hist=hist,best=pop[0]),open(f'../work/gaN_{tag}.pkl','wb'))
