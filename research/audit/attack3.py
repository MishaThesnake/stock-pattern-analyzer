"""Random twins pushed through the SAME portfolio limits as the rule. Candidates per day match the rule's own number of filled signals."""
import sys; sys.path[:0]=['.','research/lab','research/champions']
import numpy as np, pandas as pd, rules as X, run as R
d=pd.read_parquet('data/cache/us_all.parquet'); line,rs=R.market(d); on=X.ema(line,9)>X.ema(line,21); P=pd.read_parquet('data/cache/champ_portfolio.parquet'); t=pd.read_parquet('data/cache/champ_all.parquet'); t['cfg']=t.cfg.astype(str)
RU=('LUK','KULL','SHORT','LAW'); W={r:P[(P.rule==r)&(P.cfg==X.NAMES[r][0])].width.to_numpy() for r in RU}; pool={r:[] for r in RU}
for tk,g in d.groupby('ticker'):
    g=g.set_index('date')[['open','high','low','close','volume']]
    if len(g)<300: continue
    m=on.reindex(g.index).eq(True); z=rs[tk].reindex(g.index) if tk in rs else pd.Series(np.nan,g.index); F={s:X.prep(g,s) for s in(False,True)}
    if F[False]['dv'].max()<20e6: continue
    for r in RU:
        f=F[r=='SHORT']; sc=X.screen(r,f,m,z)
        if sc.any():
            q=X.pool_trades(f,next(iter(X.orders(r,f,m,z)))[1],sc,W[r],np.random.default_rng(len(g)))
            if q is not None: pool[r].append(q[['sig_date','entry_date','exit_date','R','rank']].assign(sym=tk))
rng=np.random.default_rng(5); n=300
for r in RU:
    q=pd.concat(pool[r],ignore_index=True); b=P[(P.rule==r)&(P.cfg==X.NAMES[r][0])]; a=t[(t.rule==r)&(t.cfg==X.NAMES[r][0])]; by={k:v.to_numpy() for k,v in q.groupby('entry_date').groups.items()}; mon={}
    for k in by: mon.setdefault(k.to_period('M'),[]).append(k)
    need=a.groupby('entry_date').size()
    for how in('same day, random stock','random day of the same month'):
        x=[];sz=[]
        for _ in range(n):
            ix=[]
            for day,k in need.items():
                dd=day if how[0]=='s' else (mon[day.to_period('M')][rng.integers(len(mon[day.to_period('M')]))] if day.to_period('M') in mon else None)
                if dd in by: v=by[dd]; ix.append(rng.choice(v,min(k,len(v)),replace=False))
            p=R.portfolio(q.loc[np.concatenate(ix)]); x.append(p.R.mean()); sz.append(len(p))
        x=np.array(x); print(f'{r:6s} {how:30s} rule {b.R.mean():+.3f} (n {len(b)}) null mean {x.mean():+.3f} sd {x.std():.3f} n~{np.mean(sz):.0f} p={(x>=b.R.mean()).mean():.3f}',flush=True)
g=d[d.ticker=='LXRX'].set_index('date'); dv=(g.close*g.volume); print('LXRX',dv.rolling(20).mean()['2020-12-28':'2020-12-31'].round(-5).to_dict()); print((dv['2020-12-01':'2020-12-31']/1e6).round(1).to_dict())
