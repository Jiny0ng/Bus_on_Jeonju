import numpy as np,pickle,json,sys,os
import ga as M,fin,hyp as H
n=sys.argv[1]; R=pickle.load(open(f'../work/gaC_{n}.pkl','rb')); best=R['best']; sel,h,trk=M.decode(best)
D=json.loads(open('/mnt/project-files/jeonju-bus/site/data.js',encoding='utf8').read()[len('window.D='):].rstrip().rstrip(';'))
assert all(list(a[2])==b['s'] for a,b in zip(M.OPT,D['opts'])) and len(M.OPT)==len(D['opts'])
for k in range(len(D['stops']),M.NS):
    D['stops'].append([M.N['names'][k],round(float(M.N['lat'][k]),5),round(float(M.N['lon'][k]),5),0,int(M.zone[k]),0])
LAT0=35.83; KX=111320*np.cos(np.radians(LAT0)); KY=110950
def ll(p): return [round(127.12+p[0]/KX,5),round(LAT0+p[1]/KY,5)]
for t in M.N['trunks']:
    for a,b in zip(t['stops'][:-1],t['stops'][1:]):
        if f'{a},{b}' not in D['edges']:
            p=[ll(x) for x in M.N['egeo'][(a,b)]]; f=[round(p[0][0]*1e5),round(p[0][1]*1e5)]
            for u,v in zip(p[:-1],p[1:]): f+=[round((v[0]-u[0])*1e5),round((v[1]-u[1])*1e5)]
            D['edges'][f'{a},{b}']=f
D['trunks']=[dict(no=t['no'],dir=t['dir'],s=[int(x) for x in t['stops']],full=[int(x) for x in f]) for t,f in zip(M.N['trunks'],M.N['trunk_full'])]
def st(tag):
    o=json.load(open(f'../work/C_o_{tag}.json')); return dict(time=o['time'],wait=o['wait'],direct=o['direct'],transfers=o['transfers'],gc=o['gc'],off=o['off'],nroute=o['n'],buskm=o['buskm'],unserved=o['un'],girinBusPerHour=o['기린_avg'],baekjeBusPerHour=o['백제_avg'])
def cm(a,b):
    d=np.load(f'../work/C_r_{b}.npy')[0]-np.load(f'../work/C_r_{a}.npy')[0]; w=M.Ts; f=lambda m:round(float(w[m].sum()),4)
    return dict(faster=f(d<-1),slower=f(d>1),same=f(np.abs(d)<=1),faster5=f(d<-5),slower5=f(d>5),slower10=f(d>10),mean=round(float((w*d).sum()),2))
P='15'; D['stats']=dict(cur=st(f'cur_0_{P}'),brtOnly=st(f'cur_23.2_{P}'),new=st(f'{n}_23.2_{P}'),cmp=cm(f'cur_0_{P}',f'{n}_23.2_{P}'),cmpVsBrtOnly=cm(f'cur_23.2_{P}',f'{n}_23.2_{P}'))
G=[]
for i,(s,ch) in enumerate(R['hist']):
    m=np.where(M.canT,ch[:M.NG],np.where(ch[:M.NG]==1,0,ch[:M.NG])); q,_,tk=M.decode(ch); ov=M.overlap(q,tk); G.append(dict(gen=i,score=round(float(s),2),gc=None,off=round(ov['off'],2),nroute=len(set(M.OG[q])),mode=''.join(map(str,m))))
D['gens']=G; D['newH']={int(i):round(float(x),1) for i,x in zip(sel,h)}; D['trunkH']=[float(x) for x in trk]; D['params'].update(pen=15,brtSpeed=23.2,girinHeadway=7.5,girinBuses=8,pop=32,commonLines=True)
O='/mnt/project-files/jeonju-bus/brt-plan/'; os.makedirs(O,exist_ok=True); open(O+'data.js','w',encoding='utf8').write('window.D='+json.dumps(D,ensure_ascii=False,separators=(',',':'))+';')
g=M.OG[sel]; mo=M.OM[sel]; nm=lambda k:M.GK[k][0]+('' if M.GK[k][1]=='0' else f'({M.GK[k][1]})')
s=dict(stats=D['stats'],trunkH=D['trunkH'],removed=[nm(k) for k in range(M.NG) if k not in set(g)],trimmed=sorted({nm(k) for k in g[mo==1]}),stations={t['no']+t['dir']:[M.N['names'][x] for x in t['stops']] for t in M.N['trunks']})
json.dump(s,open(O+'summary.json','w'),ensure_ascii=False,indent=1)
for k,v in D['stats'].items(): print(k,v)
print('removed',s['removed']);print('trimmed',s['trimmed'],D['trunkH'])
