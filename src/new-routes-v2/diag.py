from eq import *
b=pickle.load(open('../work/gaN_v2.pkl','rb'))['best']; e=ev(b); print({k:v for k,v in e.items() if k!='d'},score(e)); print('cur',(w*C0['time']).sum(),(w*C0['direct']).sum())
s,h,_=M.decode(b); new={}; 
for g,x in zip(M.OG[s],h): new[g]=min(new.get(g,999),x)
old={}
for g,x in zip(M.OG[s0],h0): old[g]=min(old.get(g,999),x)
for j in np.argsort(-e['d']):
    k=KD[j]; print(c.POP[k]['n'],'현재',round(T0[j],1),'변화',round(e['d'][j],2),'수요',round(100*dw[k],2),'%','존',int((GD==k).sum()))
    if e['d'][j]>.3 or c.POP[k]['n'] in('서서학동','인후2동','인후3동'):
        st=set(np.where(c.SD==k)[0]); zs=set(M.zone[i] for i in st)&set(M.SRC[GD==k])
        L=[(sum(1 for x in o[2] if M.zone[x] in zs),M.GK[o[0]],round(old.get(o[0],0)),round(new.get(o[0],0))) for o in M.OPT if o[1] in(0,3)]; print('   ',sorted({(a[1],a[2],a[3]) for a in L if a[0]>0},key=lambda a:a[1])[:14])
