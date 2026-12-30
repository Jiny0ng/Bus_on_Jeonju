import pickle,shutil,sys,numpy as np
from multiprocessing import Pool
import ga as M, ga4 as G
def one(k):
    c=G.PUB.copy(); 
    if k>=0: c[M.NG0+k]=0
    e=G.ev(c); return k,e['score'],e['gc'],e['time'],e['direct'],e['s5']
if __name__=='__main__':
    with Pool(4) as p: R=p.map(one,range(-1,M.NG-M.NG0),chunksize=1)
    b=R[0]; print('base',b); R=sorted(R[1:],key=lambda r:r[1])
    for r in R[:30]: print(M.GK[M.NG0+r[0]][0],round(r[1]-b[1],3),round(r[2]-b[2],3),round(r[3]-b[3],3),round(r[4]-b[4],4),round(r[5]-b[5],4))
    pickle.dump(R,open('../work/scr.pkl','wb'))
