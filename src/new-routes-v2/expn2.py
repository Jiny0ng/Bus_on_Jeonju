import os,sys,pickle,json,numpy as np
tag=sys.argv[1]; os.environ['CAND']=f'cand_fb_{tag}.pkl'
import ga as M,hyp as H,fin,common as c
P='/mnt/project-files/jeonju-bus/brt-plan/data.js'; D=json.loads(open(P,encoding='utf8').read()[len('window.D='):].rstrip().rstrip(';'))
R,cases,n0=pickle.load(open(f'../work/fb_{tag}.pkl','rb')); G=pickle.load(open(f'../work/gaN_{tag}.pkl','rb')); b=G['best']; C=pickle.load(open(f'../work/cand_fb_{tag}.pkl','rb')); names=M.N['names']; r1=lambda x,n=1:round(float(x),n)
NF=n0-M.NG0   # 화면용 신설 후보 수
nopt=len(D['opts']); assert nopt==sum(M.OM<3) and all(list(a[2])==o['s'] for a,o in zip(M.OPT,D['opts']))
gname=lambda g:M.GK[g][0]+('' if M.GK[g][1]=='0' else f'({M.GK[g][1]})')
on=[g for g in range(M.NG0,n0) if b[g]==0]; label={g:f'신설 {i+1}' for i,g in enumerate(on)}
def lab(g):
    if g in label: return label[g]
    v=C[g-M.NG0]; return label.get(M.NG0+v['base'],'후보')+' (의견 반영)' if 'base' in v else '후보 '+M.GK[g][0]
for g in range(M.NG0,M.NG): D['groups'].append(dict(no=lab(g),canT=False,new=True))
for o in M.OPT[nopt:]: D['opts'].append(dict(g=int(o[0]),m=3 if o[0]<n0 else 4,s=[int(x) for x in o[2]],h=15.0,se=[names[o[2][0]],names[o[2][-1]]]))
oi={}; [oi.setdefault(int(o[0]),[]).append(i) for i,o in enumerate(M.OPT) if o[1]==3]
base=R[0]; D['newH']={k:v for k,v in base[3].items()}
Pn=lambda s:np.stack([s['time'],s['wait'],s['direct'],s['c']])
sc,hc,_=M.decode(M.ZERO,True); s,h,t=M.decode(cases[0][1]); D['trunkH']=[float(x) for x in t]
Q=dict(cur=(sc,hc,[],None),brtOnly=(sc,hc,[],23.2),new=(s,h,t,23.2)); res={}
for k,(a,b_,t_,v) in Q.items():
    x=H.run(a,b_,t_,brt=v,pen=15); res[k]=x; y=H.summ(x,M.Ts); q=fin.corr(a,b_,t_); ov=M.overlap(a,t_)
    D['stats'][k]={**{i:r1(j,3) for i,j in y.items()},'off':r1(ov['off'],2),'nroute':len(set(M.OG[a])),'buskm':q['buskm'],'unserved':r1(M.unserved(a,t_),4),'girinBusPerHour':q['기린_avg'],'baekjeBusPerHour':q['백제_avg']}
def cm(a,b_):
    d=res[b_]['time']-res[a]['time']; f=lambda m:r1(M.Ts[m].sum(),4); return dict(faster=f(d<-1),slower=f(d>1),same=f(np.abs(d)<=1),faster5=f(d<-5),slower5=f(d>5),slower10=f(d>10),mean=r1((M.Ts*d).sum(),2))
D['stats']['cmp']=cm('cur','new'); D['stats']['cmpVsBrtOnly']=cm('brtOnly','new')
gs=[]; h1=pickle.load(open('../work/seed2.pkl','rb'))['hist']+pickle.load(open('../work/gaN_v2.pkl','rb'))['hist'][1:]; hist=h1+G['hist']
for i,(sco,ch) in enumerate(hist):
    ch=np.concatenate([ch[:n0],np.full(M.NG-n0,2),ch[n0:2*n0],np.full(M.NG-n0,2),ch[2*n0:]]); m=np.where(M.canT,ch[:M.NG],np.where(ch[:M.NG]==1,0,ch[:M.NG])); m[M.NG0:]=np.where(ch[M.NG0:M.NG]==0,3,2); q,_,tk=M.decode(ch)
    gs.append(dict(phase='all' if i<len(h1) else 'equity',gen=i,score=r1(sco,2),gc=None,off=r1(M.overlap(q,tk)['off'],2),nroute=len(set(M.OG[q])),nnew=int((m==3).sum()),mode=''.join(map(str,m))))
D['gens']=gs
dg={k:c.dongstat((res[k]['time'],res[k]['wait'],res[k]['direct'])) for k in res}; dens=[p['p']/p['a'] for p in c.POP]
D['dongs']=[dict(n=p['n'],pop=p['p'],density=round(dens[k]),demandShare=r1(dg['cur'].get(k,(0,0,0,0))[3],4),**({} if k not in dg['cur'] else dict(wait=r1(dg['cur'][k][1]),waitNew=r1(dg['new'][k][1]),time=r1(dg['cur'][k][0]),timeNew=r1(dg['new'][k][0]),direct=r1(dg['cur'][k][2],3),directNew=r1(dg['new'][k][2],3)))) for k,p in enumerate(c.POP)]
dd={x['n']:x for x in D['dongs']}; hh={int(i):float(x) for i,x in zip(s,h)}; O=np.array(M.Dm['O'])
NR=[]; usedD=set()
for g in on:
    p=C[g-M.NG0]; ks=[]; 
    for x in p['p']:
        if c.SD[x]>=0: ks.append(c.SD[x])
    cnt={k:ks.count(k) for k in set(ks)}; L=[dd[c.POP[k]['n']] for k in cnt if cnt[k]>=2 and 'wait' in dd[c.POP[k]['n']] and dd[c.POP[k]['n']]['demandShare']>.004]; L.sort(key=lambda x:-x['density']*x['wait'])
    zs=sorted({M.zone[x] for x in p['p']+p['q']}); L=L[:3]; L=sorted(L,key=lambda x:x['n'] in usedD); q=L[0] if L else None; usedD.add(q['n'] if q else '')
    # 이 노선을 뺐을 때의 변화
    ch=cases[0][1].copy(); ch[g]=2; a_,b_,t_=M.decode(ch); y=H.summ(H.run(a_,b_,t_,brt=23.2,pen=15),M.Ts); z0=H.summ(res['new'],M.Ts)
    fr,to=names[p['p'][0]],names[p['p'][-1]]; hw=hh[oi[g][0]]
    NR.append(dict(g=g,no=label[g],name=f'{fr} ↔ {to}',**{'from':fr,'to':to},km=r1(p['km']),h=r1(hw),optIdx=oi[g],stops=[names[x] for x in p['p']],dongs=L,odShare=r1(O[zs].sum(),4),gainMin=r1(y['time']-z0['time'],3),
      reason=(f"{q['n']}: 1km²에 {q['density']:,}명, 지금 평균 {q['wait']}분을 기다려요. " if q else '')+(f"{L[0]['n']}과 {L[1]['n']}을 한 번에 이어요." if len(L)>1 else '')))
D['newRoutes']=NR
m=cases[0][1][:M.NG0]; act={int(x) for x in M.OG[s]}; D['removedRoutes']=[gname(g) for g in range(M.NG0) if g not in act]; D['trimmedRoutes']=sorted({gname(int(g)) for g,x in zip(M.OG[s],M.OM[s]) if x==1}); D['keptRoutes']=len({int(g) for g,x in zip(M.OG[s],M.OM[s]) if x==0})
F=[]
for rr,ca in list(zip(R,cases))[1:]:
    v=ca[2]; e=dict(timeAll=[r1(base[1]['time'],2),r1(rr[1]['time'],2)],directAll=[r1(base[1]['direct'],3),r1(rr[1]['direct'],3)])
    if 'restore' in v:
        g=-rr[0]-1; oo=[i for i,o in enumerate(M.OPT) if o[0]==g and o[1]==0]; ks=[c.SD[x] for i in oo for x in M.OPT[i][2] if c.SD[x]>=0]; nn=None
        cand=[k for k in set(ks) if k in base[2] and base[2][k][3]>.002]; k=min(cand,key=lambda k:rr[2][k][0]-base[2][k][0]) if cand else None
        F.append(dict(id=f'restore-{gname(g)}',kind='restore',route=gname(g),optIdx=oo,**{'from':names[M.OPT[oo[0]][2][0]],'to':names[M.OPT[oo[0]][2][-1]]}))
    else:
        g=rr[0]; bg=M.NG0+v['base']; k=[i for i,p in enumerate(c.POP) if p['n']==v['dong']][0]
        F.append(dict(id=f"reroute-{label[bg].split()[1]}-{v['stop']}",kind='reroute',route=label[bg],stop=v['stop'],stopIdx=min((x for x in v['p'] if names[x]==v['stop']),default=int(v['p'][len(v['p'])//2])),beforeOptIdx=oi[bg],optIdx=oi[g],km=[r1(C[v['base']]['km']),r1(v['km'])]))
    if k is not None: e.update(dong=c.POP[k]['n'],dongTime=[r1(base[2][k][0],2),r1(rr[2][k][0],2)],dongWait=[r1(base[2][k][1],2),r1(rr[2][k][1],2)],dongDirect=[r1(base[2][k][2],3),r1(rr[2][k][2],3)])
    F[-1].update(effect=e,newH=rr[3])
D['feedbackAll']=F
json.dump(D,open(f'../work/D_{tag}.json','w'),ensure_ascii=False)
for k in('cur','brtOnly','new','cmp','cmpVsBrtOnly'): print(k,D['stats'][k])
print('removed',len(D['removedRoutes']),D['removedRoutes'],'trim',D['trimmedRoutes'],'kept',D['keptRoutes'])
for x in NR: print(x['no'],x['name'],x['km'],'배차',x['h'],'빼면 +',x['gainMin'],x['reason'])
for f in F: print(f['id'],f.get('km'),f.get('from'),f.get('to'),f['effect'])
pick=[f for f in F if f['kind']=='reroute' and f['stop']=='근영여고'][:1]+[f for f in F if f['kind']=='restore' and f['route']=='9']
T={'reroute':('새 노선을 우리 동네로도 돌려 주세요','근영여고 앞은 버스를 오래 기다려요. 새 노선이 여기도 들렀으면 좋겠어요.'),'restore':('없어지는 9번을 살려 주세요','9번이 없어지면 우아1동에서 버스를 더 오래 기다려야 해요. 계속 다니게 해 주세요.')}
for f in pick:
    e=f['effect']; f['title'],f['opinion']=T[f['kind']]; f['sample']=True; d=e['dongTime']; a=e['timeAll']; k=a[1]-a[0]
    f['note']=f"{e['dong']} 평균 이동시간 {d[0]:.1f}분 → {d[1]:.1f}분, 전체 평균은 "+('거의 그대로' if abs(k)<.03 else f"{abs(k):.2f}분 "+('감소' if k<0 else '증가'))
D['feedbackCases']=pick; del D['feedbackAll']
D['params'].update(newCandidates=44,newInModel=NF,gaGens=len(gs))
D['reviewed']=dict(droppedNew=3,restored=['500','550'],why='효과가 없던 신설 3개는 빼고, 2026년 1월에 새로 생긴 500번과 550번은 되살림. 그다음 지금보다 느려지는 동이 없도록 다시 조정함')
V=json.loads(open('/mnt/project-files/jeonju-bus/new-routes/data.js',encoding='utf8').read()[len('window.D='):].rstrip().rstrip(';')); v1={x['n']:x for x in V['dongs']}
D['equity']=dict(v1Stats=V['stats']['new'],restoredVsV1=[x for x in V['removedRoutes'] if x not in D['removedRoutes']],removedVsV1=[x for x in D['removedRoutes'] if x not in V['removedRoutes']],droppedNewVsV1=[x['name'] for x in V['newRoutes'] if x['name'] not in {y['name'] for y in D['newRoutes']}],dongs=[dict(n=x['n'],demandShare=x['demandShare'],time=x['time'],timeV1=v1[x['n']]['timeNew'],timeV2=x['timeNew'],v2MinusV1=r1(x['timeNew']-v1[x['n']]['timeNew'])) for x in D['dongs'] if 'time' in x])
E1=D['equity']; print({k:v for k,v in E1.items() if k not in('dongs','v1Stats')}); print('현재보다 느린 동',[(x['n'],x['time'],x['timeV2']) for x in E1['dongs'] if x['timeV2']>x['time']])
for x in sorted(E1['dongs'],key=lambda x:-x['v2MinusV1']): print(x)
O='/mnt/project-files/jeonju-bus/new-routes-v2/'; os.makedirs(O+'code',exist_ok=True); open(O+'data.js','w',encoding='utf8').write('window.D='+json.dumps(D,ensure_ascii=False,separators=(',',':'))+';')
json.dump({k:D[k] for k in('equity','stats','newRoutes','removedRoutes','trimmedRoutes','keptRoutes','dongs')}|dict(feedbackCases=[{k:v for k,v in f.items() if k!='newH'} for f in pick]),open(O+'summary.json','w'),ensure_ascii=False,indent=1)
bad=[(i,e) for i in list(D['newH'])+[int(k) for f in pick for k in f['newH']] for e in zip(D['opts'][int(i)]['s'][:-1],D['opts'][int(i)]['s'][1:]) if f'{e[0]},{e[1]}' not in D['edges']]; print('형상 없는 구간',len(bad)); print([ (f['title'],f['note']) for f in pick])
