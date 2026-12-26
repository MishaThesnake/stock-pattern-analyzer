"""Attack the LUK result: fairness of the random twin, concentration, raw bars, portfolio, universe."""
import sys; sys.path[:0]=['.','research/lab','research/champions']
import numpy as np, pandas as pd, rules as X, run as R, stats as S
pd.set_option('display.width',230,'display.max_columns',30,'display.max_rows',200)
d=pd.read_parquet('data/cache/us_all.parquet'); line,rs=R.market(d); on=X.ema(line,9)>X.ema(line,21)
P=pd.read_parquet('data/cache/champ_portfolio.parquet'); b=P[(P.rule=='LUK')&(P.cfg=='9|9|1')].copy(); W=b.width.to_numpy(); t=pd.read_parquet('data/cache/champ_all.parquet'); t['cfg']=t.cfg.astype(str); al=t[(t.rule=='LUK')&(t.cfg=='9|9|1')]
print('LUK portfolio',len(b),b.R.mean(),'all',len(al),al.R.mean())
pool=[]
for tk,g in d.groupby('ticker'):
    g=g.set_index('date')[['open','high','low','close','volume']]
    if len(g)<300: continue
    f=X.prep(g,False)
    if f['dv'].max()<50e6: continue
    m=on.reindex(g.index).eq(True); sc=X.screen('LUK',f,m,None)
    if not sc.any(): continue
    k=next(iter(X.orders('LUK',f,m,rs[tk].reindex(g.index) if tk in rs else pd.Series(np.nan,g.index))))[1]
    q=X.pool_trades(f,k,sc,W,np.random.default_rng(len(g)))
    if q is not None:
        e9=X.ema(f['c'],9); e50=f['c']; q['above9']=(f['c']>e9.shift()).reindex(q.sig_date).to_numpy(); q['green']=(f['c']>f['o']).reindex(q.sig_date).to_numpy(); pool.append(q.assign(sym=tk))
pool=pd.concat(pool,ignore_index=True); pool.to_parquet('research/audit/luk_pool.parquet'); hp=pd.read_parquet('data/cache/champ_pool.parquet'); hp=hp[hp.rule=='LUK']; print('pool mine',len(pool),pool.R.mean(),'his',len(hp),hp.R.mean())
def null(b,pool,n=4000,byday=False,seed=0):
    r=np.random.default_rng(seed); tot=np.zeros(n);cnt=0; pm=pool.entry_date.dt.to_period('M'); PM={m:g for m,g in pool.groupby(pm)}; bm=b.entry_date.dt.to_period('M')
    for m,g in b.groupby(bm):
        if m not in PM: continue
        q=PM[m]
        if not byday: tot+=q.R.to_numpy()[r.integers(0,len(q),(n,len(g)))].sum(1); cnt+=len(g)
        else:
            D=[x.R.to_numpy() for _,x in q.groupby('entry_date')]
            for k in g.groupby('entry_date').size():
                for i in range(n): x=D[r.integers(len(D))]; tot[i]+=x[r.integers(0,len(x),k)].sum()
                cnt+=k
    x=tot/cnt; return x
for nm,bb,pp in (('lead: portfolio trades vs whole pool',b,pool),('all signals vs whole pool',al,pool),('portfolio vs pool with close above EMA9(t-1)',b,pool[pool.above9]),('portfolio vs pool above EMA9 and green day',b,pool[pool.above9&pool.green]),('all vs pool above EMA9 and green',al,pool[pool.above9&pool.green])):
    for bd in(False,True):
        x=null(bb,pp,4000 if not bd else 1500,bd); print(f'{nm:50s} day-clustered={bd} rule {bb.R.mean():+.3f} random {x.mean():+.3f} sd {x.std():.3f} p={(x>=bb.R.mean()).mean():.4f}')
# top-ranked random twin: same portfolio selection applied to the random entries
pl=R.portfolio(pool.sort_values('entry_date')); print('random pool through the same portfolio, strongest first',len(pl),pl.R.mean(),'; rank effect in pool: top half rank',pool[pool['rank']>pool['rank'].median()].R.mean(),'bottom',pool[pool['rank']<=pool['rank'].median()].R.mean())
# concentration
s=b.sort_values('R',ascending=False); tot=b.R.sum(); print('total R',tot)
for k in(1,3,5,10,16): print('without best',k,round(s.R.iloc[k:].mean(),3),'share',round(s.R.head(k).sum()/tot,2))
print('by year net sum',b.groupby(b.entry_date.dt.year).R.agg(['size','sum','mean']).round(2).T.to_string())
yr=b.groupby(b.entry_date.dt.year).R.sum().sort_values(); print('without best 2 years',b[~b.entry_date.dt.year.isin(yr.index[-2:])].R.mean(),list(yr.index[-2:]))
print('pre-2020',b[b.entry_date<'2020'].R.agg(['size','mean']).to_dict(),'2020+',b[b.entry_date>='2020'].R.agg(['size','mean']).to_dict())
print(s.head(16)[['sym','sig_date','entry_date','exit_date','entry','stop','exit','R','pct','width']].to_string())
for r in s.head(8).itertuples():
    g=d[d.ticker==r.sym].set_index('date'); i=g.index.get_loc(r.sig_date); j=g.index.get_loc(r.exit_date); print('\n',r.sym,r.R); print(g.iloc[max(0,i-3):j+2][['open','high','low','close','volume']].round(3).to_string())
gs=d.assign(pc=d.groupby('ticker').close.shift()); gs=gs[(gs.close/gs.pc>3)|(gs.close/gs.pc<1/3)]; print('day moves beyond 3x in universe',len(gs)); al2=al.merge(gs[['ticker','date']],left_on='sym',right_on='ticker'); print('of these inside LUK trades +-65d',((al2.date<=al2.exit_date)&(al2.date>=al2.sig_date-pd.Timedelta(days=95))).sum())
last=d.groupby('ticker').date.max(); print('last-date spread',(last<'2026-01-01').sum(),'of',len(last)); dv=d.assign(x=d.close*d.volume); print('tickers present per year',dv.groupby(dv.date.dt.year).ticker.nunique().to_dict())
