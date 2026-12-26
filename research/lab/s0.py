"""S0: 4H trend + 1H pullback momentum. Rules: PROTOCOL.md. Engine 1 = numba bar-by-bar loop. Needs the lab environment (numba)."""
import sys; sys.path[:0] = ['.', 'research/lab']
from itertools import product
import numpy as np, pandas as pd
from numba import njit
from falcon import fx
from manual4 import costs
SYMS = ['XAUUSD', 'EURUSD', 'GBPUSD', 'USDJPY']
GRID = list(product(('50/200', '20/50'), (20, 50), (3, 1), ('rsi', 'none'), ('2R', '3R', 'trail'))); NAMES = ['|'.join(map(str, g)) for g in GRID]; BASE = NAMES[0]; HOLD = 120

def one_hour(h):
    """Index = bar completion on the New York + 7h clock."""
    d = h[['open', 'high', 'low', 'close']].copy(); d.index = h.index.tz_convert('America/New_York').tz_localize(None) + pd.Timedelta(hours=8); d = d[~d.index.duplicated()]; d.index.name = None; return d

def four_hour(d):
    g = d.groupby((d.index - pd.Timedelta(minutes=1)).floor('4h') + pd.Timedelta(hours=4)); return g.agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'), close=('close', 'last'))

ema = lambda x, n: x.ewm(span=n, adjust=False).mean()
def signals(d, only=None):
    """{config: (signal, stop)}; everything known at the close of each 1H bar."""
    H = four_hour(d); c = d.close; A = fx.atr(d); r = fx.rsi(c); low8 = d.low.rolling(8).min(); e20 = ema(c, 20); st = (low8 - .25*A).to_numpy(); ok = np.arange(len(d)) >= 1000
    tr = {k: ((ema(H.close, a) > ema(H.close, b)) & (H.close > ema(H.close, a))).astype(float).reindex(d.index, method='ffill').fillna(0).to_numpy() > 0 for k, a, b in (('50/200', 50, 200), ('20/50', 20, 50))}
    pl = {p: ((d.low <= ema(c, p)).rolling(8).max() > 0).to_numpy() for p in (20, 50)}; br = {k: ((c > d.high.shift().rolling(k).max()) & (c > e20)).to_numpy() for k in (3, 1)}; mo = {'rsi': ((r > 50) & (r > r.shift())).to_numpy(), 'none': np.ones(len(d), bool)}
    return {n: (ok & tr[t] & pl[p] & br[k] & mo[m], st) for n, (t, p, k, m, x) in zip(NAMES, GRID) if only is None or n in only}, A.to_numpy()

@njit(cache=True)
def sim(o, h, l, c, A, sig, stop, mult, trail, hold, slip):
    """Market order at the next open. Stop checked before target in each bar; gaps fill at the open. slip = extra loss on stop fills, in ATR."""
    out = []; n = len(c); t = 0
    while t < n - 1:
        if not sig[t]: t += 1; continue
        j = t + 1; e = o[j]; s = stop[t]; r = e - s
        if not (r >= .5*A[t] and r <= 6*A[t]): t += 1; continue
        tp = e + mult*r if mult > 0 else np.inf; cur = s; hi = c[j]; k = j; px = np.nan
        while k < n:
            if k - j >= hold: px = o[k]; break
            if l[k] <= cur: px = (min(o[k], cur) if k > j else cur) - slip*A[t]; break
            if h[k] >= tp: px = max(o[k], tp) if k > j else tp; break
            if trail > 0: hi = max(hi, c[k]); cur = max(cur, hi - trail*A[t])
            k += 1
        if np.isnan(px): break
        out.append((t, j, k, e, s, px)); t = k if k - j < hold else k - 1
        if t < j: t = j
    return out
EXIT = {'2R': (2., 0.), '3R': (3., 0.), 'trail': (0., 3.)}

def run(d, cost, short, only=None, slip=0., raw=False):
    """d = 1H bars in real prices. Returns trades for each configuration. R is after costs, cost is in R."""
    x = fx.mirror(d) if short else d; S, A = signals(x, only); o, h, l, c = (x[k].to_numpy() for k in ('open', 'high', 'low', 'close')); day = x.index.to_numpy().astype('datetime64[D]').astype(float); out = []
    for n, (sig, st) in S.items():
        m, tr = EXIT[n.rsplit('|', 1)[1]]; t = np.array(sim(o, h, l, c, A, sig, st, m, tr, HOLD, slip)).reshape(-1, 6)
        if not len(t): continue
        i, j, k = t[:, 0].astype(int), t[:, 1].astype(int), t[:, 2].astype(int); e, s, p = t[:, 3:].T; r = e - s; C = ((abs(e) + abs(p))*cost['side']/100 + abs(e)*cost['swap']/100*(day[k] - day[j]))/r
        out.append(pd.DataFrame(dict(cfg=n, short=short, i=i, entry_date=x.index[j], exit_date=x.index[k], entry=abs(e), stop=abs(s), exit=abs(p), R=(p - e)/r - C, cost=C)))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()

def both(sym, d, **kw): px = float(d.close.iloc[-1]); return pd.concat([run(d, costs(sym, s, px), s, **kw) for s in (False, True)], ignore_index=True).assign(sym=sym)

def shuffle(d, rng):
    """No-edge twin of a market: whole trading days in random order within each 2-year block. Keeps the daily shape, volatility and overall drift; destroys trends longer than a day."""
    L = np.log(d); pc = L.close.shift().fillna(L.open.iloc[0]).to_numpy(); rel = L.to_numpy() - pc[:, None]; day = (d.index - pd.Timedelta(minutes=1)).normalize(); code, u = pd.factorize(day); first = np.flatnonzero(np.r_[True, np.diff(code) > 0]); last = np.r_[first[1:], len(d)]; blk = u.year//2; order = np.concatenate([rng.permutation(np.flatnonzero(blk == b)) for b in np.unique(blk)]); ix = np.concatenate([np.arange(first[k], last[k]) for k in order]); rel = rel[ix]; cl = L.open.iloc[0] + np.cumsum(rel[:, 3]); base = np.r_[L.open.iloc[0], cl[:-1]]; return pd.DataFrame(np.exp(rel + base[:, None]), d.index, d.columns)
