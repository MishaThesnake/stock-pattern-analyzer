"""Truncation test with the lead's own functions: signals (and trades already closed) computed on data cut at a random date must equal the full-data ones."""
import sys; sys.path[:0]=['.','research/lab','research/champions']
import numpy as np, pandas as pd, rules as X, run as R, s0
from falcon import fx
d=pd.read_parquet('data/cache/us_all.parquet'); rng=np.random.default_rng(7)
tk=d.groupby('ticker').agg(n=('close','size'),dv=('close','size')); big=(d.assign(x=d.close*d.volume).groupby('ticker').x.median()); names=list(rng.choice(big[(big>3e7)&(tk.n>800)].index,220,replace=False))
def facts(d):
    line,rs=R.market(d); return X.ema(line,9)>X.ema(line,21),rs,line
on,rs,line=facts(d)
COLS=['LUK','LAW','KULL','VCP','KELL','PIVOT','SHORT']; tot={k:[0,0,0,0,0] for k in COLS}
for cut in pd.to_datetime(['2012-05-17','2018-11-07','2021-02-10','2024-08-21']):
    dc=d[d.date<=cut]; on2,rs2,line2=facts(dc); print(cut.date(),'market line max diff',float((line.reindex(line2.index)-line2).abs().max()),'market flag diffs',int((on.reindex(on2.index)!=on2).sum()),'rank diffs',int(((rs.reindex(rs2.index)[rs2.columns]-rs2).abs()>1e-6).sum().sum()),flush=True)
    for t in names:
        a=d[d.ticker==t].set_index('date'); b=a[a.index<=cut]
        if len(b)<300: continue
        for name in COLS:
            fa,fb=X.prep(a,name=='SHORT'),X.prep(b,name=='SHORT'); A=X.orders(name,fa,on.reindex(a.index).eq(True),rs[t].reindex(a.index)); B=X.orders(name,fb,on2.reindex(b.index).eq(True),rs2[t].reindex(b.index))
            for (cfg,ka),(_,kb) in zip(A,B):
                sa=pd.Series(ka['sig'],a.index).eq(True)[:len(b)].to_numpy(); sb=pd.Series(kb['sig'],b.index).eq(True).to_numpy(); tot[name][0]+=sb.sum(); tot[name][1]+=(sa!=sb).sum()
                for z in('stop','trig'):
                    u=np.asarray(ka[z],float)[:len(b)][sb]; w=np.asarray(kb[z],float)[sb]; tot[name][4]+=int((~np.isclose(u,w,rtol=1e-6)).sum())
                ta,tb=X.trade(fa,cfg,ka),X.trade(fb,cfg,kb)
                if tb is not None:
                    m=tb.merge(ta if ta is not None else tb.iloc[:0],on='entry_date',how='left',suffixes=('','_f')); tot[name][2]+=len(m); tot[name][3]+=int((~np.isclose(m.R,m.R_f,equal_nan=False)).sum())
print(pd.DataFrame(tot,index=['signals','signal diffs','trades','trade diffs','stop/trigger diffs']).T)
for s in s0.SYMS:
    h=s0.one_hour(fx.hourly(s))
    for short in(False,True):
        x=fx.mirror(h) if short else h; full,_=s0.signals(x); bad=n=0
        for q in rng.integers(3000,len(x)-1,6):
            c,_=s0.signals(x.iloc[:q])
            for k in c: n+=c[k][0].sum(); bad+=(c[k][0]!=full[k][0][:q]).sum()+(~np.isclose(c[k][1],full[k][1][:q],equal_nan=True)).sum()
        print('S0',s,short,'signals',n,'diffs',bad)
