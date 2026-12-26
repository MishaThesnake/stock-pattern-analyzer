"""S0 null check, effect of the truncated null on LUK without its three best trades, what part of the LUK grid is independent."""
import sys; sys.path[:0]=['.','research/lab','research/champions']
import numpy as np, pandas as pd, rules as X, judge as J
P=pd.read_parquet('data/cache/champ_portfolio.parquet'); L=P[P.rule=='LUK']; b=L[L.cfg=='9|9|1']
k=set(b.sort_values('R',ascending=False).head(3).sym+b.sort_values('R',ascending=False).head(3).sig_date.astype(str))
g=L.assign(top=(L.sym+L.sig_date.astype(str)).isin(k)); print('LUK grid avg R, and without the same 3 trades'); z=pd.DataFrame(dict(all=g.groupby('cfg').R.mean(),n=g.groupby('cfg').size(),without3=g[~g.top].groupby('cfg').R.mean())).reindex(X.NAMES['LUK']); print(z.round(3).to_string()); print('configs up:',(z['all']>0).sum(),'without those 3:',(z.without3>0).sum(),'of 16')
print('LUK BASE by width at entry, portfolio:'); print(b.groupby(pd.cut(b.width,[0,.02,.05,.08])).R.agg(['size','mean','sum']).round(3)); print('month CI',J.line(b)['lo90'],J.line(b)['hi90'],'without 3 best',J.line(b.sort_values('R').iloc[:-3]))
for r in X.GRIDS:
    q=P[P.rule==r]; b=q[q.cfg==X.NAMES[r][0]]; s=b.R.sort_values(ascending=False); print(r,'BASE net',round(b.R.mean(),3),'without best 1%',round(s.iloc[max(1,len(s)//100):].mean(),3))
t=pd.read_parquet('data/cache/champ_all.parquet'); t['cfg']=t.cfg.astype(str)
import pandas as pd
d=pd.read_parquet('data/cache/us_all.parquet'); first=d.groupby('ticker').date.min(); print('first-date: share of tickers starting after 2012', (first>'2012-12-31').mean())
from falcon import data
names=set(data.ftmo_stocks(data.stocks_long()).values()); print('FTMO names',len(names))
for r in X.GRIDS:
    a=t[(t.rule==r)&(t.cfg==X.NAMES[r][0])]; i=a.sym.isin(names); print(r,'FTMO',i.sum(),round(a[i].R.mean(),3),'other',(~i).sum(),round(a[~i].R.mean(),3))
