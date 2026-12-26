"""F1, F3 and F8 written again from PROTOCOL.md with plain loops; shares only the price files with lib.py. Compares every trade of the check years."""
import sys; sys.path.insert(0, '.')
import numpy as np, pandas as pd
from falcon import data
from lib import ETF
D = pd.read_parquet('data/cache/us_all.parquet'); last = D.date.max(); have = set(D.ticker.unique()); B = {t: g.set_index('date')[['open', 'high', 'low', 'close', 'volume']].sort_index() for t, g in D.groupby('ticker') if t not in ETF}; B |= {t: x.loc[:last] for t, x in data.stocks_long().items() if t not in have and t not in ETF}
n = pd.concat([pd.Series(1, x.index) for x in B.values()]).groupby(level=0).sum(); cal = n.index[n > 500].sort_values(); pos = {d: i for i, d in enumerate(cal)}
DV, RET = {}, {}
for t, x in B.items(): x = x.reindex(cal); B[t] = x; DV[t] = (x.close*x.volume).rolling(250, min_periods=200).mean(); RET[t] = (x.close/x.close.shift() - 1).clip(-.5, .5)
DV = pd.DataFrame(DV); RET = pd.DataFrame(RET); line = (1 + RET[DV.shift() > 5e6].mean(axis=1).fillna(0)).cumprod().to_numpy(); months = [i for i in range(len(cal)) if i == 0 or cal[i].month != cal[i-1].month]; member = {}; cur = set()
for i in range(len(cal)):
    if i in set(months[-1:]) or i == 0 or cal[i].month != cal[i-1].month: cur = set(DV.iloc[i].dropna().nlargest(50).index)
    member[i] = cur
names = sorted(set().union(*member.values())); Q = {}
for t in names:
    x = B[t]; c = x.close.to_numpy(); r = lambda k: np.concatenate([np.full(k, np.nan), c[k:]/c[:-k] - 1]); pc = np.r_[np.nan, c[:-1]]; tr = np.fmax(x.high - x.low, np.fmax(abs(x.high - pc), abs(x.low - pc))); d1 = pd.Series(r(1))
    Q[t] = dict(o=x.open.to_numpy(), l=x.low.to_numpy(), c=c, atr=pd.Series(np.where(np.isnan(pc), np.nan, np.asarray(tr, float))).rolling(20, min_periods=15).mean().to_numpy(), raw=.4*r(63) + .2*r(126) + .2*r(189) + .2*r(252), sm=r(126)/(d1.rolling(126, min_periods=63).std().to_numpy()*np.sqrt(126)), m50=pd.Series(c).rolling(50, min_periods=45).mean().to_numpy(), hi=pd.Series(pc).rolling(20).max().to_numpy())
u = np.diff(line, prepend=np.nan); g = ls = 0.; rsi = np.full(len(cal), np.nan)
for i in range(1, len(cal)): g = max(u[i], 0) if i == 1 else .5*g + .5*max(u[i], 0); ls = max(-u[i], 0) if i == 1 else .5*ls + .5*max(-u[i], 0); rsi[i] = 100 - 100/(1 + g/max(ls, 1e-12))
m200 = pd.Series(line).rolling(200).mean().to_numpy(); ok = lambda t, i: t in member[i] and Q[t]['c'][i] > 5
def sig(fam, i, st):
    if fam == 'F1':
        wk = (cal[i] + pd.Timedelta(days=1)).isocalendar()[:2]; hit = rsi[i] < 10 and wk not in st
        if hit: st.add(wk)
        if not hit or not line[i] > m200[i]: return []
        return sorted([(-Q[t]['raw'][i], t) for t in names if ok(t, i) and Q[t]['raw'][i] == Q[t]['raw'][i]])
    if not line[i] > m200[i]: return []
    if fam == 'F3':
        a = [t for t in names if ok(t, i) and Q[t]['raw'][i] == Q[t]['raw'][i]]; v = pd.Series({t: Q[t]['raw'][i] for t in a}).rank(pct=True); return sorted((-Q[t]['raw'][i], t) for t in a if v[t] >= .7 and Q[t]['c'][i] > Q[t]['hi'][i])
    if i and cal[i].isocalendar()[:2] == cal[i-1].isocalendar()[:2]: return []
    return sorted((-Q[t]['sm'][i], t) for t in names if ok(t, i) and Q[t]['sm'][i] > 0)[:3]
def trade(fam, k, hold, ma, per, slots):
    P, out, st, want = {}, [], set(), []
    for i in range(len(cal)):
        day = cal[i]
        for t in [t for t, p in P.items() if p['go'] and Q[t]['o'][i] == Q[t]['o'][i]]: out.append((t, P[t]['d'], day, P[t]['e'], Q[t]['o'][i], P[t]['r'])); del P[t]
        for t in [t for t, p in P.items() if Q[t]['o'][i] <= p['s']]: out.append((t, P[t]['d'], day, P[t]['e'], Q[t]['o'][i], P[t]['r'])); del P[t]
        k2 = 0
        if pd.Timestamp('2016-01-01') <= cal[i-1] if i else False:
            for _, t in want:
                if k2 >= per or len(P) >= slots: break
                o, a = Q[t]['o'][i], Q[t]['atr'][i-1]
                if t in P or not o > 0 or not a > 0 or k*a >= .5*o: continue
                r = max(k*a, .005*o); P[t] = dict(d=day, e=o, r=r, s=o - r, n=0, go=False, c=o); k2 += 1
        for t, p in list(P.items()):
            c = Q[t]['c'][i]
            if c != c: continue
            p['c'] = c
            if Q[t]['l'][i] <= p['s']: out.append((t, p['d'], day, p['e'], p['s'], p['r'])); del P[t]; continue
            p['n'] += 1; p['go'] = p['n'] >= hold or bool(ma and c < Q[t]['m50'][i])
        want = sig(fam, i, st)
    out += [(t, p['d'], cal[-1], p['e'], p['c'], p['r']) for t, p in P.items()]; x = pd.DataFrame(out, columns='sym entry_date exit_date e x r'.split()); x['R'] = (x.x - x.e - .0007*(x.e + x.x) - .00022*x.e*(x.exit_date - x.entry_date).dt.days)/x.r; return x
T = pd.read_pickle('data/cache/r2/trades.pkl')
for fam, kw in (('F1', dict(k=2.5, hold=5, ma=0, per=6, slots=12)), ('F3', dict(k=3, hold=10**6, ma=1, per=3, slots=8)), ('F8', dict(k=3, hold=20, ma=0, per=3, slots=6))):
    x = trade(fam, **kw); y = T[T.fam == fam]; j = x.merge(y, on=['sym', 'entry_date'], how='inner', suffixes=('', '_l')); print(fam, f'rebuild {len(x)} trades {x.R.mean():+.4f}R | first version {len(y)} trades {y.R.mean():+.4f}R | same entries {len(j)}, of those same result {int((abs(j.R - j.R_l) < .001).sum())}')
