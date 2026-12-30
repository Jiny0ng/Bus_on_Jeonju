import pickle,numpy as np
from multiprocessing import Pool
from eq import M,KD,c,ev
b=np.array(pickle.load(open('../work/gaN_eq.pkl','rb'))['best']); N=M.NG; ix={k[0]:i for i,k in enumerate(M.GK)}
S={'base':b}; on=[g for g in range(116,N) if b[g]==0]
for t in [[g] for g in on]+[[ix['N18'],ix['N29'],ix['N40']],[ix['N18'],ix['N40']],[ix['N29'],ix['N40']],[ix['N18'],ix['N29']]]:
    x=b.copy(); x[[g for g in t]]=2; S['-'.join(M.GK[g][0] for g in t)]=x
def f(kv): return kv[0],ev(kv[1])
if __name__=='__main__':
    with Pool(4) as p:
        for k,e in p.imap(f,S.items()): j=np.argsort(-e['d'])[:3]; print(k,round(e['time'],3),round(e['gc'],3),round(e['direct'],4),round(e['s5'],4),e['n'],[round(x,1) for x in e['gb']],[(c.POP[KD[i]]['n'],round(float(e['d'][i]),2)) for i in j],flush=True)
