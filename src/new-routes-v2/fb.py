# 시민 의견 시연 사례: (1) 폐지 제안된 노선 되살리기 (2) 신설 노선이 요청 정류장을 들르게 바꾸기
import os,sys,pickle,numpy as np
tag=sys.argv[1]
if len(sys.argv)==2:
    import cand as K, ga as M, common as c
    C=pickle.load(open('../work/cand_use.pkl','rb')); b=pickle.load(open(f'../work/gaN_{tag}.pkl','rb'))['best']; on=[i for i in range(len(C)) if b[M.NG0+i]==0]
    V=[];u=K.u
    top=[k for k in np.argsort(-K.s) if c.ZD[k]>=0][:260]
    for i in on:
        x=C[i]; best=[]; zs={M.zone[q] for q in x['p']+x['q']}; P=np.array([[M.ZX[z],M.ZY[z]] for z in zs])
        for k in top:
            d=np.hypot(*(P-K.Z[k]).T).min()
            if not 450<d<1500: continue
            r=[K.path(x['a'],k),K.path(k,x['b']),K.path(x['b'],k),K.path(k,x['a'])]
            if not all(r): continue
            j=lambda p,q:p+q[1:] if p[-1]==q[0] else None
            # 경유점에서 같은 정류장으로 이어지게 다시 찾기
            def via(A,B):
                p=K.path(A,k); 
                try: _,w=K.nx.single_source_dijkstra(K.G,p[-1],weight='w')
                except Exception: return None
                E=[e for e in K.stops(B) if e in w]; return p+w[min(E,key=_.get)][1:] if E else None
            p,q=via(x['a'],x['b']),via(x['b'],x['a'])
            if not p or not q or len(set(p))<len(p)-1 or len(set(q))<len(q)-1: continue
            km=(M.km(p)+M.km(q))/2
            if km>x['km']*1.35: continue
            best.append((u[K.near(k,400)].sum()/(1+km-x['km']),k,p,q,km))
        for _,k,p,q,km in sorted(best,key=lambda t:-t[0])[:2]: V.append(dict(base=i,via=int(k),dong=c.POP[c.ZD[k]]['n'],stop=M.N['names'][K.stops(k)[int(np.argmin([np.hypot(*(K.XY[s]-K.Z[k])) for s in K.stops(k)]))]],no=x['no']+'v',p=[int(a) for a in p],q=[int(a) for a in q],a=x['a'],b=x['b'],km=km))
    V=[v for v in V if v['stop']=='근영여고']
    pickle.dump(C+V,open(f'../work/cand_fb_{tag}.pkl','wb')); print(len(V),[(C[v['base']]['no'],v['stop'],v['dong'],round(v['km'],1)) for v in V])
else:
    os.environ['CAND']=f'cand_fb_{tag}.pkl'
    import ga as M,hyp as H,common as c
    from multiprocessing import Pool
    b=pickle.load(open(f'../work/gaN_{tag}.pkl','rb'))['best']; C=pickle.load(open(f'../work/cand_fb_{tag}.pkl','rb')); n0=len(b)//2-1; X=M.NG-n0
    B=np.concatenate([b[:n0],np.full(X,2),b[n0:2*n0],np.full(X,2),b[2*n0:]]); cases=[('base',B,None)]
    for i in range(n0,M.NG):
        v=C[i-M.NG0]; ch=B.copy(); ch[M.NG0+v['base']]=2; ch[i]=0; ch[M.NG+i]=ch[M.NG+M.NG0+v['base']]; cases.append((i,ch,v))
    rem=[g for g in range(M.NG0) if (2 if not M.canT[g] and B[g]==2 else B[g])==2]
    want=[g for g in rem if M.GK[g][0] in ('9',)]
    for g in want: ch=B.copy(); ch[g]=0; ch[M.NG+g]=2; cases.append((-g-1,ch,dict(restore=M.GK[g])))
    def one(t):
        s,h,k=M.decode(t[1]); r=H.run(s,h,k,brt=23.2,pen=15); return t[0],H.summ(r,M.Ts),c.dongstat((r['time'],r['wait'],r['direct'])),{int(i):round(float(x),1) for i,x in zip(s,h)},M.unserved(s,k)
    with Pool(4) as p: R=p.map(one,cases,chunksize=1)
    D0={c.POP[k]['n']:v for k,v in R[0][2].items()}; print('base',{k:round(float(v),3) for k,v in R[0][1].items()})
    for r,t in zip(R[1:],cases[1:]):
        d={c.POP[k]['n']:v for k,v in r[2].items()}; dt=float(r[1]['time']-R[0][1]['time']); v=t[2]
        if 'restore' in v: q=sorted((d[k][0]-D0[k][0],k) for k in d)[:2]; print('복구',v['restore'],round(dt,3),'미도달',round(r[4],5),q)
        else: print('경유',C[v['base']]['no'],v['stop'],v['dong'],round(v['km'],1),'전체',round(dt,3),'동 시간',round(D0[v['dong']][0],2),'->',round(d[v['dong']][0],2),'대기',round(D0[v['dong']][1],2),'->',round(d[v['dong']][1],2))
    pickle.dump((R,cases,n0),open(f'../work/fb_{tag}.pkl','wb'))
