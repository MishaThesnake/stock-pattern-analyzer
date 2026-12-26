"""His-reading match; DSR trial variance; filled-order selection; clustered null for KULL and SHORT; volume adjustment."""
import sys; sys.path[:0]=['.','research/lab','research/champions']
import numpy as np, pandas as pd, rules as X, run as R, stats as S
pd.set_option('display.width',220,'display.max_columns',30)
t=pd.read_parquet('data/cache/champ_all.parquet'); t['cfg']=t.cfg.astype(str); t['gross']=t.R+t.cost
a=pd.read_csv('research/audit/luk_trades_hisreading.csv',parse_dates=['sig_date','exit_date']); a=a[a['mode']=='next_open']; y=t[(t.rule=='LUK')&(t.cfg=='9|9|1')]
m=a.merge(y,left_on=['ticker','sig_date'],right_on=['sym','sig_date'],how='outer',suffixes=('','_h')); j=m[m.R.notna()&m.gross.notna()]
print('LUK next open under his reading: mine',len(a),a.R.mean(),'his',len(y),y.gross.mean(),'shared',len(j),'same R',(abs(j.R-j.gross)<.01).sum(),'only mine',m.gross.isna().sum(),'only his',m.R.isna().sum(),'; differing exits',j[abs(j.R-j.gross)>=.01].why.value_counts().to_dict())
for nm,q in(('entry width<2%',y[y.width<.02]),('2-5%',y[y.width.between(.02,.05)]),('>5%',y[y.width>.05])): print('his LUK',nm,len(q),'net R',q.R.mean(),'sum',q.R.sum())
P=pd.read_parquet('data/cache/champ_portfolio.parquet'); st,en=pd.Timestamp('2005-06-01'),pd.Timestamp('2026-03-11')
sh={};W={}
for r in X.GRIDS: M=S.weekly(P[P.rule==r],X.NAMES[r],st,en); W[r]=M; sh[r]=S.sharpe(M.to_numpy())
allsh=np.concatenate(list(sh.values()))
for r in X.GRIDS:
    x=W[r].iloc[:,0]; print(r,'weekly sharpe',round(float(S.sharpe(x)),4),'std own grid',round(sh[r].std(ddof=1),4),'std all',round(allsh.std(ddof=1),4),'DSR own',round(S.dsr(x,sh[r],160)[0],4),'DSR all 112',round(S.dsr(x,allsh,160)[0],4))
# selection among filled orders
rng=np.random.default_rng(0)
for r in('LAW','KULL','VCP'):
    b=t[(t.rule==r)&(t.cfg==X.NAMES[r][0])]; base=R.portfolio(b); alt=[R.portfolio(b.assign(rank=rng.random(len(b)))).R.mean() for _ in range(10)]; print(r,'all fills',len(b),round(b.R.mean(),4),'portfolio strongest-first',len(base),round(base.R.mean(),4),'random order',round(np.mean(alt),4),'+-',round(np.std(alt),4))
pool=pd.read_parquet('data/cache/champ_pool.parquet')
for r in X.GRIDS:
    b=P[(P.rule==r)&(P.cfg==X.NAMES[r][0])]; p=pool[pool.rule==r]; gb=b.R+b.cost; gp=p.R+p.cost; D={k:[g.to_numpy() for _,g in q.groupby('entry_date').R] for k,q in p.groupby(p.entry_date.dt.to_period('M'))}; n=800; z=np.zeros(n); c=0
    for mo,g in b.groupby(b.entry_date.dt.to_period('M')):
        if mo not in D: continue
        for k in g.groupby('entry_date').size():
            for i in range(n): x=D[mo][rng.integers(len(D[mo]))]; z[i]+=x[rng.integers(0,len(x),k)].sum()
            c+=k
    z/=c; print(r,'rule net',round(b.R.mean(),3),'pool net',round(p.R.mean(),3),'clustered null mean',round(z.mean(),3),'sd',round(z.std(),3),'p',(z>=b.R.mean()).mean(),'| gross rule',round(gb.mean(),3),'gross pool',round(gp.mean(),3),'cost rule',round(b.cost.mean(),3),'cost pool',round(p.cost.mean(),3))
d=pd.read_parquet('data/cache/us_all.parquet')
for s,x in(('AAPL','2020-08-31'),('NVDA','2024-06-10'),('TSLA','2022-08-25'),('CMG','2024-06-26')):
    g=d[d.ticker==s].set_index('date'); i=g.index.searchsorted(pd.Timestamp(x)); print(s,'split day: close',g.close.iloc[i-3:i+3].round(2).tolist(),'volume before/after 20d median',g.volume.iloc[i-20:i].median(),g.volume.iloc[i:i+20].median())
