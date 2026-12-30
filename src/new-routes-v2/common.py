import numpy as np,json,pickle,ga as M
POP=json.loads(open('/mnt/project-files/jeonju-bus/site/pop.js',encoding='utf8').read().split('=',1)[1].strip().rstrip(';'))
LON=np.array(M.N['lon']);LAT=np.array(M.N['lat'])
def inside(x,y,ring):
    p=np.array(ring).reshape(-1,2); a,b=p,np.roll(p,-1,0); c=((a[:,1]>y)!=(b[:,1]>y)); 
    with np.errstate(all='ignore'): return (c&(x<(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1])+a[:,0])).sum()%2==1
SD=np.full(M.NS,-1)
for i in range(M.NS):
    for k,d in enumerate(POP):
        if any(inside(LON[i],LAT[i],r) for r in d['r']): SD[i]=k;break
ZD=np.full(M.NZ,-1)
for z in range(M.NZ):
    s=SD[M.zone==z]; s=s[s>=0]
    if len(s): ZD[z]=np.bincount(s).argmax()
def dongstat(r):   # r: time,wait,direct,c  -> 동별 (출발 기준) 평균
    o={}
    for k in range(len(POP)):
        i=np.where(ZD[M.SRC]==k)[0]
        if len(i) and M.Ts[i].sum()>0: w=M.Ts[i]; o[k]=tuple(float((w*x[i]).sum()/w.sum()) for x in r[:3])+(float(w.sum()),)
    return o
