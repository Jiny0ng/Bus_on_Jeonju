import numpy as np,json,pickle,sys,os,hyp as H,ga as M
from concurrent.futures import ThreadPoolExecutor
def plan(n):
    if n=='cur': s,h,_=M.decode(M.ZERO,True); return s,h,[]
    if n=='pub': raise SystemExit
    return M.decode(pickle.load(open(f'../work/gaN_{n}.pkl','rb'))['best'])
F=M.N['trunk_full']; gir=set(F[0])|set(F[1]); bj=set(F[2])|set(F[3])
gz={M.zone[s] for s in gir}; bz={M.zone[s] for s in bj}
def corr(s,h,trk):
    v={}; tot=tr=0
    for st,hh in [(M.OPT[i][2],x) for i,x in zip(s,h)]+[(F[i],x) for i,x in enumerate(trk)]:
        for a,b in zip(st[:-1],st[1:]):
            if a==b: continue
            za,zb=M.zone[a],M.zone[b]; km=M.elen[(a,b)]/1000*840/hh; tot+=km
            for nm,Z in(('기린',gz),('백제',bz)):
                if za in Z and zb in Z: v.setdefault(nm,{}).setdefault((min(za,zb),max(za,zb)),0); v[nm][(min(za,zb),max(za,zb))]+=60/hh; tr+=km
    o={k+'_'+q:round(float(f(list(x.values()))),1) for k,x in v.items() for q,f in(('avg',np.mean),('max',np.max))}
    o['trunk_km_share']=round(tr/tot,3); o['buskm']=round(tot); return o
if __name__=='__main__':
    n,brt,pen=sys.argv[1],float(sys.argv[2]) or None,float(sys.argv[3]); s,h,t=plan(n); r=H.run(s,h,t,brt=brt,pen=pen)
    o={k:round(float(v),3) for k,v in H.summ(r,M.Ts).items()}; o.update(corr(s,h,t),n=len(set(M.OG[s])),off=round(M.overlap(s,t)['off'],2),un=round(M.unserved(s,t),4),trk=list(map(float,t)))
    m=M.OM[s];g=M.OG[s];o.update(keep=len(set(g[m==0])),cut=len(set(g[m==1])))
    H_=np.array([h[g==x].min() for x in set(g)]); o['h_le15']=int((H_<=15).sum()); o['h_gt40']=int((H_>40).sum())
    np.save(f'../work/N_r_{n}_{sys.argv[2]}_{sys.argv[3]}.npy',np.stack([r['time'],r['wait'],r['direct'],r['c']])); json.dump(o,open(f'../work/N_o_{n}_{sys.argv[2]}_{sys.argv[3]}.json','w'),ensure_ascii=False); print(n,brt,pen,o)
