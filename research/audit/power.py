"""Planted edge: does the mark set find it? Weekly R, 1085 weeks, 16 configs, correlation .7, 30% of weeks active, true weekly Sharpe s in EVERY config, or in 4 of 16."""
import sys; sys.path[:0]=['research/lab']
import numpy as np, stats as S
r=np.random.default_rng(3)
def g(s,share):
    f=r.standard_t(4,(1085,1)); z=np.sqrt(.7)*f+np.sqrt(.3)*r.standard_t(4,(1085,16)); a=r.random((1085,1))<.3; x=z*a; x/=np.sqrt(2*.3); m=np.zeros(16); m[:int(16*share)]=s; return x+m
for s in(0,.05,.1,.15):
    for share in(1,.25):
        R=[]
        for i in range(100): M=g(s,share); R.append((S.pbo(M)['pbo']<.2,S.spa(M,B=500,seed=i)[1]<.05,S.dsr(M[:,0],S.sharpe(M),160)[0]>=.95))
        R=np.array(R); print('weekly sharpe',s,'share of grid with edge',share,'pass PBO<20%',R[:,0].mean(),'SPA',R[:,1].mean(),'DSR',R[:,2].mean(),'all three',R.all(1).mean(),flush=True)
