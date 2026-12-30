import pickle,numpy as np
from multiprocessing import Pool
from eq import M,KD,c,ev
b=np.array(pickle.load(open('../work/gaN_eqf.pkl','rb'))['best']); N=M.NG; ix={k[0]:i for i,k in enumerate(M.GK)}
S={'base':b}
def st(d):
    x=b.copy()
    for k,v in d.items(): x[ix[k]]=0 if v is not None else 2; x[N+ix[k]]=v if v is not None else 2
    return x
S['-21']=st({'N21':None})
for f in(0,1,3,4): S[f'21f{f}']=st({'N21':f})
for f in(0,1,2,3): S[f'-21+4f{f}']=st({'N21':None,'N4':f}); S[f'21+4f{f}']=st({'N4':f})
for n in('N14','N2','N10','N23','N37','N27','N20'): S['-21+'+n]=st({'N21':None,n:1})
def f(kv): return kv[0],ev(kv[1])
if __name__=='__main__':
    with Pool(4) as p:
        for k,e in p.imap(f,S.items()): j=np.argsort(-e['d'])[:3]; print(k,round(e['time'],3),round(e['gc'],3),round(e['direct'],4),round(e['s5'],4),e['n'],[round(x,1) for x in e['gb']],[(c.POP[KD[i]]['n'],round(float(e['d'][i]),2)) for i in j],flush=True)
