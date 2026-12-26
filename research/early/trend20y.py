"""20-year test of the trend setup on metals and crypto. Usage: python research/early/trend20y.py"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd
from backtest import job
from falcon.engine import stats
M={'metals':{'metal':('trend',)},'metals+crypto':{'metal':('trend',),'crypto':('trend',)}}
if __name__=='__main__':
    for n,s in M.items():
        for lab,a,e,k in [('2006-2026','2006-01-01','2026-12-18',1),('2x costs','2006-01-01','2026-12-18',2),('2006-2017','2006-01-01','2017-12-31',1),('2018-2026','2018-01-01','2026-12-18',1)]:
            _,_,c,t=job((n,'ftmo',s,a,e,{},0,k)); print(n,lab,stats(c,t))
            if lab=='2006-2026':
                y=c.equity.groupby(c.index.year).last(); y=y/y.shift().fillna(1)-1; print('  yearly %',{int(i):round(100*v,1) for i,v in y.items()}); print('  top5 trades share of total R: %.0f%%'%(100*t.R.nlargest(5).sum()/t.R.sum()))
        r={q:tuple('random' for _ in v) for q,v in s.items()}; x=[job((n,'ftmo',r,'2006-01-01','2026-12-18',{},i,1)) for i in range(10)]
        z=[stats(c,t) for _,_,c,t in x]; print(n,'RANDOM avgR',round(np.mean([q['avgR'] for q in z]),3),'pct_yr',round(np.mean([q['pct_yr'] for q in z]),1),'range',min(q['pct_yr'] for q in z),max(q['pct_yr'] for q in z))
