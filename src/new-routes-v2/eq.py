import numpy as np,pickle,ga as M,hyp as H,fin,common as c
rng=np.random.default_rng(3); col=M.Ts.sum(0)
sm=M.Ts[:, :]  # 도착지 표본: 나빠지는 동의 수요도 포함되게 섞어 뽑기
sd=[i for i in range(len(M.SRC)) if c.ZD[M.SRC[i]]>=0]; dw=np.zeros(len(c.POP))
for i in sd: dw[c.ZD[M.SRC[i]]]+=M.Ts[i].sum()
mix=.5*col/col.sum(); W2=np.zeros(M.NZ)
for i in sd: W2+=M.Ts[i]/dw[c.ZD[M.SRC[i]]]
mix=mix+.5*W2/W2.sum(); p=mix/mix.sum(); n=220; ds=np.sort(rng.choice(M.NZ,n,replace=False,p=p)); pi=1-(1-p[ds])**n; w=M.Ts[:,ds]/pi; w=w/w.sum(1,keepdims=True)*M.Ts.sum(1,keepdims=True)
GD=c.ZD[M.SRC]; KD=[k for k in range(len(c.POP)) if (GD==k).any()]
def dong(x): return np.array([(w[GD==k]*x[GD==k]).sum()/w[GD==k].sum() for k in KD])
s0,h0,_=M.decode(M.ZERO,True); C0=H.run(s0,h0,[],ds,pen=15); T0=dong(C0['time']); CB=H.run(s0,h0,[],ds,pen=15,brt=23.2)['time']; TK0=fin.corr(s0,h0,[])
def ev(ch):
    s,h,t=M.decode(ch); r=H.run(s,h,t,ds,pen=15,brt=23.2); d=dong(r['time'])-T0; q=fin.corr(s,h,t)
    return dict(time=float((w*r['time']).sum()),gc=float((w*r['c']).sum()),direct=float((w*r['direct']).sum()),d=d,un=M.unserved(s,t),gb=(q['기린_avg'],q['백제_avg']),s5=float(w[r['time']-CB>5].sum()),n=len(set(M.OG[s])))
def score(e): return e['gc']+60*max(0,.745-e['direct'])+30*e['s5']+300*e['un']+30*max(0,e['gb'][0]/32.8-.94)+30*max(0,e['gb'][1]/15.4-.98)+.12*float(np.maximum(0,e['d']-.3).sum())
