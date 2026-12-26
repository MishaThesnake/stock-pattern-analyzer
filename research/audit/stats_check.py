"""Check stats.py against textbook definitions re-coded here, plus size simulations."""
import sys; sys.path[:0]=['.','research/lab']
import numpy as np, pandas as pd
from itertools import combinations
from scipy.stats import norm, skew, kurtosis
import stats as S
r=np.random.default_rng(1)
# PSR / DSR
x=r.standard_t(4,600)*.5+.05; s=x.mean()/x.std(ddof=1)
psr=norm.cdf(s*np.sqrt(len(x)-1)/np.sqrt(1-skew(x)*s+(kurtosis(x,fisher=False)-1)/4*s*s)); print('psr',S.psr(x),psr)
tr=r.normal(0,.04,48); N=160; g=.5772156649; sr0=np.sqrt(tr.var(ddof=1))*((1-g)*norm.ppf(1-1/N)+g*norm.ppf(1-1/(N*np.e))); print('sr0',S.dsr(x,tr,N)[1],sr0)
# PBO naive
def pbo(M,B=16):
    T=len(M)//B*B; bl=np.split(M[:T],B); n=0;k=0
    sh=lambda z:z.mean(0)/z.std(0,ddof=1)
    for c in combinations(range(B),B//2):
        a=sh(np.concatenate([bl[i] for i in c])); b=sh(np.concatenate([bl[i] for i in range(B) if i not in c])); i=a.argmax(); w=(b<=b[i]).sum()/(len(b)+1); n+=w<=.5;k+=1
    return n/k
M=r.normal(0,1,(330,16)); print('pbo noise',S.pbo(M)['pbo'],pbo(M)); M[:,3]+=.15; print('pbo edge',S.pbo(M)['pbo'],pbo(M))
# CPCV: path count
print('cpcv paths',len(S.cpcv(M)))
# size: how often each passes on null, weekly sparse correlated grids (common factor .8)
def grid(T,K,rho,mu=0.,p=1.):
    f=r.standard_t(4,(T,1)); e=r.standard_t(4,(T,K)); z=(np.sqrt(rho)*f+np.sqrt(1-rho)*e)
    act=(r.random((T,1))<p); return (z+mu)*act
for lab,T,K,rho,p in (('S0-like',1140,48,.6,1),('stock-like sparse',1085,16,.7,.3)):
    w=[];h=[];pb=[];d=[]
    for i in range(300):
        M=grid(T,K,rho,0,p); a,b=S.spa(M,B=500,seed=i); w.append(a);h.append(b); d.append(S.dsr(M[:,0],S.sharpe(M),160)[0])
        if i<40: pb.append(S.pbo(M)['pbo'])
    w,h,d=map(np.array,(w,h,d)); print(lab,'null: white<5%',(w<.05).mean(),'spa<5%',(h<.05).mean(),'dsr>95%',(d>.95).mean(),'pbo mean',np.mean(pb),'pbo<20%',np.mean(np.array(pb)<.2))
