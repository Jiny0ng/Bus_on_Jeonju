import sys,time,pickle,numpy as np
from multiprocessing import Pool
import eq
from eq import M,KD,c
LIM=float(sys.argv[1]); LAM=float(sys.argv[2])
def sc(e): return e['gc']+60*max(0,.711-e['direct'])+30*e['s5']+300*e['un']+30*max(0,e['gb'][0]/32.8-.94)+30*max(0,e['gb'][1]/15.4-.985)+LAM*float(np.maximum(0,e['d']+.25).sum())
def f(ch):
    try: e=eq.ev(ch); return sc(e),e
    except Exception as x: return 1e9,None
if __name__=='__main__':
    t0=time.time(); NG=M.NG; b=np.array(pickle.load(open('../work/gaN_s0.pkl','rb'))['best']); hist=[]
    rng=np.random.default_rng(int(sys.argv[3])); key=['752','810','337','820','82','530','2002','103','59','1001','1002','420','9','220']
    kg=[g for g in range(116) if M.GK[g][0] in key]
    keep={g for g in range(116) if M.GK[g][0] in('500','501','550')}
    def nb(b,gs):
        L=[]
        for g in gs:
            if g in keep: continue
            if g>=116:
                for v in(0,2) :
                    if (b[g]==0)!=(v==0): n=b.copy();n[g]=v;L.append(n)
                if b[g]: continue
            elif b[g]==0 or b[g]==1:
                n=b.copy();n[g]=2;L.append(n)
            else:
                for fl in(1,2):
                    n=b.copy();n[g]=0;n[NG+g]=fl;L.append(n)
                continue
            for d in(-1,1):
                if 0<=b[NG+g]+d<5: n=b.copy();n[NG+g]+=d;L.append(n)
        return L
    ks=[g for g in keep]
    with Pool(4) as p:
        s,e=p.map(f,[b])[0]; print(s,e['time'],flush=True); it=0; stall=0
        while time.time()-t0<LIM:
            gs=kg if it<0 else list(rng.choice(132,34,replace=False)); L=nb(b,gs); R=p.map(f,L,chunksize=1)
            o=sorted(range(len(L)),key=lambda i:R[i][0]); imp=[i for i in o if R[i][0]<s-1e-3]
            # 상위 변화들을 겹쳐서 시험
            C=[]; m=b.copy()
            for i in imp[:8]:
                dff=np.where(L[i]!=b)[0]
                if (m[dff]==b[dff]).all(): m=m.copy(); m[dff]=L[i][dff]; C.append(m)
            RC=p.map(f,C,chunksize=1) if C else []
            A=[(R[i][0],L[i],R[i][1]) for i in imp[:1]]+[(r[0],x,r[1]) for r,x in zip(RC,C)]
            if A:
                a=min(A,key=lambda x:x[0]); s,b,e=a; stall=0
            else: stall+=1
            hist.append((s,b.copy())); pickle.dump(dict(hist=hist,best=b),open('../work/gaN_eq.pkl','wb')); it+=1
            w=np.argsort(-e['d'])[:5]; print(it,round(time.time()-t0),round(s,3),round(e['time'],2),round(e['direct'],4),e['n'],round(e['s5'],4),[round(x,1) for x in e['gb']],[(c.POP[KD[j]]['n'],round(float(e['d'][j]),2)) for j in w],flush=True)
            if stall>5: break
    print('done')
