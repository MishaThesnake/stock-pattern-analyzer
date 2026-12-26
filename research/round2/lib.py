"""Round 2 test bench: point-in-time universes, one simulator for every family, matched random entries. Signals use bars up to t; orders fill at the open of t+1."""
import sys; sys.path[:0] = ['.', 'research/round2']
import pathlib
from itertools import product
import numpy as np, pandas as pd
try: from numba import njit
except ImportError: njit = lambda **k: lambda f: f          # the live paper tracker has few bars and runs without numba
CACHE = pathlib.Path('data/cache/r2'); CACHE.mkdir(exist_ok=True, parents=True); T = pd.Timestamp
COST = dict(stock=(.07, .0220), crypto=(.115, .0822), metal=(.0164, .026))          # % per side, % per night
ETF = set('GOOGL SPY QQQ IWM DIA EEM EFA GLD SLV USO UNG TLT HYG LQD XLF XLE XLK XLV XLI XLP XLY XLU XLB XLRE XLC XOP XBI XRT XME SMH SOXX SOXL SOXS TQQQ SQQQ UVXY VXX SVXY VIXY TZA TNA FAS FAZ UPRO SPXU SPXL SPXS SDS SSO QLD QID GDX GDXJ NUGT JNUG DUST ARKK IVV VOO VTI VEA VWO IEF SHY BND AGG EWZ EWJ FXI KWEB INDA MDY IYR VNQ KRE RSP OIH IBB TBT UCO SCO LABU LABD TSLL NVDL MSTU IBIT FBTC GBTC ETHE BITO JNK BIL SGOV JEPI JEPQ SCHD VUG VTV IWF IWD IJH IJR IEMG VXUS MUB EMB TIP SH PSQ YINN YANG BOIL KOLD'.split())

def fill(d):
    """us_all lacks AAPL and some other early-alphabet names. They are added from the second source (2010 on), up to the same last day."""
    from falcon import data
    have = set(d.ticker.unique()); X = [x.loc[:d.date.max()].rename_axis('date').reset_index().assign(ticker=t) for t, x in data.stocks_long().items() if t not in have]; print('added from the second source:', len(X), [x.ticker.iloc[0] for x in X][:40], flush=True); return pd.concat([d] + [x[['ticker', 'date', 'open', 'high', 'low', 'close', 'volume']] for x in X], ignore_index=True)

def panel(kind):
    """dict of date x name frames for the names that ever belong, plus `elig` (member on that day) and `mkt` (market line)."""
    p = CACHE/f'{kind}.pkl'
    if p.exists(): return pd.read_pickle(p)
    if kind in ('stock', 'mid'):
        d = pd.read_parquet('data/cache/us_all.parquet'); d = fill(d); d = d[~d.ticker.isin(ETF)]; d['dv'] = d.close*d.volume
        W = {k: d.pivot(index='date', columns='ticker', values=k) for k in ('open', 'high', 'low', 'close', 'volume', 'dv')}; W = {k: v[v.notna().sum(axis=1) > 500] for k, v in W.items()}
        dv = W.pop('dv'); a = dv.rolling(250, min_periods=200).mean(); first = ~pd.Series(a.index.strftime('%Y%m'), a.index).duplicated(); rk = a[first].rank(axis=1, ascending=False).shift(0)
        m = (rk <= 50) if kind == 'stock' else (rk > 50) & (rk <= 200); el = m.reindex(a.index).ffill().fillna(False).astype(bool) & (W['close'] > 5) & W['close'].notna()
        liquid = a.shift() > 5e6; mk = W['close'].pct_change(fill_method=None).clip(-.5, .5).where(liquid).mean(axis=1).fillna(0).add(1).cumprod()
    elif kind == 'crypto':
        import pit_crypto; _, w = pit_crypto.world(); w = {s: x[~x.index.duplicated()] for s, x in w.items()}; W = {k: pd.DataFrame({s: x[k] for s, x in w.items()}).sort_index() for k in ('open', 'high', 'low', 'close', 'volume')}
        a = (W['close']*W['volume']).rolling(20, min_periods=20).mean(); el = (a.rank(axis=1, ascending=False) <= 30) & W['close'].notna(); mk = W['close']['BTCUSD'].ffill()
    else:
        from falcon import data; w = {s: x for s, x in data.stooq().items() if s in data.METALS}; W = {k: pd.DataFrame({s: x[k] for s, x in w.items()}).sort_index() for k in ('open', 'high', 'low', 'close', 'volume')}; el = W['close'].notna(); mk = W['close']['XAUUSD'].ffill()
    keep = el.columns[el.any()]; W = {k: v[keep] for k, v in W.items()} | dict(elig=el[keep], mkt=mk); pd.to_pickle(W, p); return W

def feats(W, kind):
    c, h, l, o, v = (W[k] for k in ('close', 'high', 'low', 'open', 'volume')); pc = c.shift(); F = dict(W); bars = 365 if kind == 'crypto' else 252; q = bars//4
    tr = np.maximum(h - l, np.maximum((h - pc).abs(), (l - pc).abs())); F['atr'] = tr.rolling(20, min_periods=15).mean()
    for n in (20, 50, 200): F[f'ma{n}'] = c.rolling(n, min_periods=int(n*.9)).mean()
    r = lambda n: c.pct_change(n, fill_method=None); F['raw'] = .4*r(q) + .2*r(2*q) + .2*r(3*q) + .2*r(4*q); F['rs'] = F['raw'].where(W['elig']).rank(axis=1, pct=True)
    F['ema21'] = c.ewm(span=21, adjust=False, min_periods=21).mean(); F['vx'] = v/v.shift().rolling(50, min_periods=30).mean(); F['smooth'] = r(2*q)/(r(1).rolling(2*q, min_periods=q).std()*np.sqrt(2*q))
    m = W['mkt']; d = m.diff(); up = d.clip(lower=0).ewm(alpha=.5, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); F['mrsi'] = 100 - 100/(1 + up/dn.replace(0, 1e-12)); F['mok'] = m > m.rolling(200).mean()
    return F

@njit(cache=True)
def sim(O, H, L, C, A, X, score, day, a, z, k, hold, trail, per, slots, side, night):
    """X: exit when the close is below it (nan = off). trail: stop follows the highest close minus trail x ATR (0 = off). score nan = no signal. Rows: entry, exit, name, R after all costs, spread and commission in R (without swap)."""
    n = O.shape[1]; out = []; on = np.zeros(n, np.bool_); e = np.zeros(n); r = np.zeros(n); st = np.zeros(n); hc = np.zeros(n); t0 = np.zeros(n, np.int64); bars = np.zeros(n, np.int64); leave = np.zeros(n, np.bool_); last = np.zeros(n); ld = np.zeros(n, np.int64); gone = np.zeros(n, np.bool_); cnt = 0
    def rec(j, t, px):
        q = side*(e[j] + px)/r[j]; c = q + night*e[j]*(day[t] - day[t0[j]])/r[j]; return (float(t0[j]), float(t), float(j), (px - e[j])/r[j] - c, q)
    for t in range(a + 1, len(day)):
        if cnt == 0 and t > z + 1: break
        late = 0; gone[:] = False                     # stopped out after the open: the slot and the name are not free for this morning's entries
        for j in range(n):
            if not on[j]: continue
            if np.isnan(C[t, j]):
                if day[t] - day[ld[j]] > 10 or t == len(day) - 1: out.append(rec(j, t, last[j])); on[j] = False; cnt -= 1
                continue
            px = -1.
            if leave[j]: px = O[t, j]
            elif L[t, j] <= st[j]:
                px = min(O[t, j], st[j])
                if O[t, j] > st[j]: late += 1; gone[j] = True
            if px >= 0: out.append(rec(j, t, px)); on[j] = False; cnt -= 1; continue
            bars[j] += 1; last[j] = C[t, j]; ld[j] = t; hc[j] = max(hc[j], C[t, j])
            if trail > 0 and A[t, j] == A[t, j]: st[j] = max(st[j], hc[j] - trail*A[t, j])
            if C[t, j] < X[t, j] or bars[j] >= hold: leave[j] = True
            if t == len(day) - 1: out.append(rec(j, t, C[t, j])); on[j] = False; cnt -= 1
        if t - 1 > z: continue
        s = score[t - 1]; new = 0
        for j in np.argsort(-s):                      # nan sorts last
            if s[j] != s[j] or new >= per or cnt + late >= slots: break
            if on[j] or gone[j] or not (O[t, j] > 0) or not (A[t - 1, j] > 0) or k*A[t - 1, j] >= .5*O[t, j]: continue
            new += 1; e[j] = O[t, j]; r[j] = max(k*A[t - 1, j], .005*O[t, j]); st[j] = e[j] - r[j]; t0[j] = t; on[j] = True; leave[j] = False; bars[j] = 1; hc[j] = C[t, j]; last[j] = C[t, j]; ld[j] = t; cnt += 1
            if L[t, j] <= st[j]: out.append(rec(j, t, st[j])); on[j] = False; cnt -= 1; late += 1
            elif C[t, j] < X[t, j] or bars[j] >= hold: leave[j] = True
    return out

class Bench:
    def __init__(s, kind):
        s.kind = kind; s.F = F = feats(panel(kind), kind); s.days = F['close'].index; s.day = s.days.values.astype('datetime64[D]').astype(np.int64); s.names = F['close'].columns
        s.np = [np.ascontiguousarray(F[k].to_numpy(float)) for k in ('open', 'high', 'low', 'close', 'atr')]; s.off = np.full(F['close'].shape, np.nan); s.el = F['elig'].to_numpy(); s.side, s.night = (x/100 for x in COST['stock' if kind == 'mid' else kind])
    def span(s, a, z): return int(s.days.searchsorted(T(a))), int(s.days.searchsorted(T(z), side='right')) - 1
    def run(s, score, a, z, k, hold=10**6, trail=0., ma=None, per=3, slots=8):
        i, j = s.span(a, z); x = s.off if ma is None else np.ascontiguousarray(s.F[ma].to_numpy(float)); sc = np.ascontiguousarray(score.to_numpy(float) if hasattr(score, 'to_numpy') else score)
        t = pd.DataFrame(sim(*s.np, x, sc, s.day, i, j, float(k), hold, float(trail), per, slots, s.side, s.night), columns=['t0', 't1', 'j', 'R', 'cost']); t['entry_date'], t['exit_date'], t['sym'] = s.days[t.t0.astype(int)], s.days[t.t1.astype(int)], s.names[t.j.astype(int)]; return t.sort_values('t0', kind='stable').reset_index(drop=True)
    def random(s, score, a, z, rng, sameday, **kw):
        """Same number of signals per signal day, on random member names; sameday=False also moves them to random days (blocks keep their size)."""
        i, j = s.span(a, z); sc = score.to_numpy(float); n = np.isfinite(sc[i:j+1]).sum(1); R = np.full(sc.shape, np.nan)
        if not sameday: n = rng.permutation(n)
        for q in np.flatnonzero(n): m = np.flatnonzero(s.el[i+q]); pick = rng.permutation(m)[:n[q]]; R[i+q, pick] = rng.random(len(pick))
        return s.run(R, a, z, **kw)

def ci(t, level=.8, B=2000, seed=0):
    """Range of the average R when whole calendar months are redrawn."""
    g = t.groupby(t.entry_date.dt.to_period('M')).R.agg(['sum', 'count']).to_numpy(); r = np.random.default_rng(seed).integers(0, len(g), (B, len(g))); m = g[r].sum(1); return tuple(np.quantile(m[:, 0]/m[:, 1], [(1-level)/2, (1+level)/2]))
def line(t):
    if len(t) < 20: return dict(n=len(t), win=np.nan, R=np.nan, lo=np.nan, hi=np.nan, R2x=np.nan, less3=np.nan)
    lo, hi = ci(t); return dict(n=len(t), win=100*(t.R > 0).mean(), R=t.R.mean(), lo=lo, hi=hi, R2x=(t.R - t.cost).mean(), less3=t.R.sort_values().iloc[:-3].mean())
