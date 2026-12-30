import pickle,numpy as np,itertools
from multiprocessing import Pool
from eq import M,KD,c,ev
b=np.array(pickle.load(open('../work/gaN_eq_a.pkl','rb'))['best']); N=M.NG; ix={k:i for i,k in enumerate(M.GK)}
def st(*a):
    x=b.copy()
    for k,m,f in a: g=ix[k]; x[g]=m; x[N+g]=f
    return x
g=lambda k:(int(b[ix[k]]),int(b[N+ix[k]]))
R1=('752','0');
S={'base':b}
for f in (2,3): S[f'752f{f}']=st((R1,0,f))
for k in [('530','0'),('2002','0'),('59','0'),('103','1'),('103','2'),('2001','0'),('108','0'),('9','0')]:
    for f in (1,2,3):
        if g(k)!=(0,f): S[f'752f3+{k}{f}']=st((R1,0,3),(k,0,f))
def f(kv): e=ev(kv[1]); n=[c.POP[k]['n'] for k in KD]; d=dict(zip(n,e['d'])); return kv[0],e,d
if __name__=='__main__':
    print({k:g(k) for k in ix if k[0] in('752','530','2002','59','103','2001','108','9','810','337','820','82','1001','1002')})
    with Pool(4) as p:
        for k,e,d in p.imap(f,S.items()): print(k,round(e['time'],3),round(e['gc'],3),round(e['direct'],4),round(e['s5'],4),e['n'],[round(x,1) for x in e['gb']],{x:round(float(d[x]),2) for x in('동서학동','인후1동','호성동')},'max',round(float(max(d.values())),2),flush=True)
