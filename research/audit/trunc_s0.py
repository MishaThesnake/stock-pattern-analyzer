import sys; sys.path[:0]=[".","research/lab"]
import numpy as np, pandas as pd, s0
from falcon import fx
rng=np.random.default_rng(7)
for s in s0.SYMS:
    h=s0.one_hour(fx.hourly(s))
    for short in(False,True):
        x=fx.mirror(h) if short else h; full,_=s0.signals(x); bad=n=0
        for q in rng.integers(3000,len(x)-1,6):
            c,_=s0.signals(x.iloc[:q])
            for k in c: n+=c[k][0].sum(); bad+=(c[k][0]!=full[k][0][:q]).sum()+(~np.isclose(c[k][1],full[k][1][:q],equal_nan=True)).sum()
        print('S0',s,short,'signals',n,'diffs',bad)
