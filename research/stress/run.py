"""Seven stress tests, terms in PROTOCOL.md. Usage: run.py base|t1|t2|t3|t4|t5|t67"""
import sys, types, os; os.environ.setdefault('OMP_NUM_THREADS', '1'); sys.path[:0] = ['.', 'research/round2']
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, itertools
from multiprocessing import Pool
m = types.ModuleType('AlgorithmImports'); m.QCAlgorithm = object; sys.modules['AlgorithmImports'] = m
G3, G = {}, {}; exec(open('quantconnect/third_strategy.py', encoding='utf-8').read(), G3); exec(open('quantconnect/qc_new_rules.py', encoding='utf-8').read(), G)
NAMES = ('RSI2', 'DIP', 'DOWN3', 'GAP', 'STOCH'); PX = ('open', 'high', 'low', 'close')
MID = dict(RSI2=(10, 2.5, 10), DIP=(10, 2.5, 5), DOWN3=(3, 2.5, 10), GAP=(1.05, 3, 60), STOCH=(.3, 2.5, 20))
GRID = dict(RSI2=((5, 10, 15), (2, 2.5, 3), (7, 10, 13)), DIP=((5, 10, 15), (2, 2.5, 3), (3, 5, 7)), DOWN3=((2, 3, 4), (2, 2.5, 3), (7, 10, 13)), GAP=((1.04, 1.05, 1.06), (2.5, 3, 3.5), (40, 60, 80)), STOCH=((.2, .3, .4), (2, 2.5, 3), (15, 20, 25)))

def rule(F, n, x, k, hold):
    c, o, h, l, el, rs, raw = (F[q] for q in ('close', 'open', 'high', 'low', 'elig', 'rs', 'raw')); mok = F['mok'].to_numpy(bool)[:, None]; at, lim = 'atr', None
    up = el & (c > F['ma50']) & (F['ma50'] > F['ma200'])
    if n == 'RSI2': s, leave, per, slots, at, lim = up & (rs >= .8) & (F['rsi2'] < x), c > F['ma5'], 8, 8, 'atr14', .5
    elif n == 'DIP':
        days = c.index; low = F['mrsi'] < x; wk = pd.Series((days + pd.Timedelta(days=1)).to_period('W-SUN'), days); s, leave, per, slots = el & (low & ~wk.where(low).duplicated()).to_numpy()[:, None] & mok, None, 6, 12
    elif n == 'DOWN3':
        s = up & (rs >= .7) & mok; dn = c < c.shift()
        for i in range(x): s &= dn.shift(i, fill_value=False)
        leave, per, slots = c > F['ma5'], 3, 8
    elif n == 'GAP': s, leave, per, slots = el & (o >= x*c.shift()) & (c >= o) & (F['vx'] >= 2) & mok, None, 3, 8
    else: lo5, hi5 = l.rolling(5).min(), h.rolling(5).max(); s, leave, per, slots = el & (c > F['ma200']) & (rs >= .85) & (c - lo5 <= x*(hi5 - lo5)) & mok, ~(rs >= .85), 3, 8
    return raw.where(s), leave, F[at].to_numpy(float), dict(k=k, hold=hold, per=per, slots=slots, lim=lim)

def prep(W): return G['features']({q: W[q] for q in (*PX, 'volume', 'elig', 'mkt')})
def px(F): return [F[q].to_numpy(float) for q in ('open', 'low', 'close')] + [F['close'].index.values.astype('datetime64[D]').astype(np.int64)]
def signals(F, s, a): S = s.to_numpy(float).copy(); S[:int(F['close'].index.searchsorted(pd.Timestamp(a)))] = np.nan; return G['order'](S)
def one(F, n, x, k, hold, a='2005-02-01', q=None):
    s, leave, A, kw = rule(F, n, x, k, hold); q = signals(F, s, a) if q is None else q
    return pd.DataFrame(G['simulate'](px(F), A, q, None if leave is None else leave.to_numpy(bool), **kw), columns=['s', 'a', 'R', 'cost'])
def allfive(F, a='2005-02-01'): return {n: one(F, n, *MID[n], a=a) for n in NAMES}
def txt(t): return f'n {len(t):5d}, win {100*(t.R > 0).mean():3.0f}%, R {t.R.mean():+.3f}, total {t.R.sum():+.0f}R' if len(t) else 'no trades'

def scramble(W, rng):
    O, H, L, C, V = (W[q].to_numpy(float) for q in (*PX, 'volume')); days = W['close'].index; mk = W['mkt'].to_numpy(float); mr = np.r_[1, mk[1:]/mk[:-1]]
    ff = pd.DataFrame(C).ffill().to_numpy(); pc = np.vstack([np.full(C.shape[1], np.nan), ff[:-1]]); g = O/pc; g[~np.isfinite(g)] = 1.
    X = [g, H/O, L/O, C/O, V]; Y = [x.copy() for x in X]; mr2 = mr.copy(); ok = np.isfinite(C)
    for y in np.unique(days.year):
        r = np.flatnonzero(days.year == y); p = rng.permutation(len(r)); mr2[r] = mr[r[p]]; b = ok[r]; full = np.flatnonzero(b.all(0))
        for x, z in zip(X, Y): z[np.ix_(r, full)] = x[np.ix_(r[p], full)]
        for j in np.flatnonzero(b.any(0) & ~b.all(0)):
            src = r[p][b[p, j]]; dst = r[b[:, j]]
            for x, z in zip(X, Y): z[dst, j] = x[src, j]
    g, hh, ll, cc, v = Y; ret = np.where(ok, g*cc, 1.); first = np.array([C[np.flatnonzero(ok[:, j])[0], j] if ok[:, j].any() else np.nan for j in range(C.shape[1])])
    cum = np.exp(np.cumsum(np.log(ret), 0)); lead = np.array([cum[np.flatnonzero(ok[:, j])[0], j] if ok[:, j].any() else 1. for j in range(C.shape[1])]); cl = np.where(ok, cum/lead*first, np.nan); op = cl/cc
    f = lambda a: pd.DataFrame(a, days, W['close'].columns); return dict(open=f(op), high=f(op*hh), low=f(op*ll), close=f(cl), volume=f(v), elig=W['elig'], mkt=pd.Series(np.cumprod(mr2)*mk[0], days))

def noisy(W, rng):
    c, h, l = W['close'], W['high'], W['low']; s = .1*((h - l)/c).rolling(20, min_periods=5).mean().bfill().to_numpy(float); Z = {q: W[q]*np.exp(rng.normal(size=c.shape)*s) for q in PX}
    top = np.fmax(np.fmax(Z['open'], Z['close']), Z['high']); bot = np.fmin(np.fmin(Z['open'], Z['close']), Z['low']); return dict(W, open=Z['open'], close=Z['close'], high=top, low=bot)

def init(): global W0; import lib; W0 = lib.panel('stock')
def w2(i): F = prep(scramble(W0, np.random.default_rng(1000 + i))); return {n: (len(t), t.R.mean()) for n, t in allfive(F).items()}
def w3(i): F = prep(noisy(W0, np.random.default_rng(2000 + i))); return {n: (len(t), t.R.mean()) for n, t in allfive(F).items()}
def w4(i):
    global F0
    if 'F0' not in globals(): F0 = prep(W0); globals()['Q0'] = {n: signals(F0, rule(F0, n, *MID[n])[0], '2005-02-01') for n in NAMES}
    out = {}; rng = np.random.default_rng(3000 + i)
    for n in NAMES: q = {t: [j for j in v if rng.random() > .2] for t, v in Q0[n].items()}; t = one(F0, n, *MID[n], q=q); out[n] = (len(t), (t.R - t.cost*rng.random(len(t))).mean())
    return out
def w5(a):
    global F0
    if 'F0' not in globals(): F0 = prep(W0)
    t = one(F0, *a); return (*a, len(t), t.R.mean())

def ranks(lo, hi):
    import lib; d = lib.fill(pd.read_parquet('data/cache/us_all.parquet')); d = d[~d.ticker.isin(lib.ETF)]; W = {k: d.pivot(index='date', columns='ticker', values=k) for k in (*PX, 'volume')}; W = {k: v[W['close'].notna().sum(axis=1) > 500] for k, v in W.items()}
    a = (W['close']*W['volume']).rolling(250, min_periods=200).mean(); first = ~pd.Series(a.index.strftime('%Y%m'), a.index).duplicated(); rk = a[first].rank(axis=1, ascending=False)
    el = ((rk > lo) & (rk <= hi)).reindex(a.index).ffill().fillna(False).astype(bool) & (W['close'] > 5) & W['close'].notna(); mk = W['close'].pct_change(fill_method=None).clip(-.5, .5).where(a.shift() > 5e6).mean(axis=1).fillna(0).add(1).cumprod(); keep = el.columns[el.any()]
    return {k: v[keep] for k, v in W.items()} | dict(elig=el[keep], mkt=mk)

def second(market):
    import lib
    if market == 'US': from falcon import data; D = {t: x for t, x in data.stocks_long().items() if t not in lib.ETF}; W = {k: pd.DataFrame({t: x[k] for t, x in D.items()}).sort_index() for k in (*PX, 'volume')}; n, liq = 300, 5e6
    else: d = pd.read_parquet('data/raw/ohlcv750.parquet'); d = d[d.market == market].drop_duplicates(['date', 'ticker']); d['date'] = pd.to_datetime(d.date); W = {k: d.pivot(index='date', columns='ticker', values=k) for k in (*PX, 'volume')}; n, liq = 100, 1e6
    W = {k: v[W['close'].notna().sum(axis=1) > n] for k, v in W.items()}; c = W['close']; a = (c*W['volume']).rolling(250, min_periods=200).mean(); first = ~pd.Series(a.index.strftime('%Y%m'), a.index).duplicated()
    el = (a[first].rank(axis=1, ascending=False) <= 50).reindex(a.index).ffill().fillna(False).astype(bool) & (c > (5 if market == 'US' else 1)); mk = c.pct_change(fill_method=None).clip(-.5, .5).where(a.shift() > liq).mean(axis=1).fillna(0).add(1).cumprod(); keep = el.columns[el.any()]
    return {k: v[keep] for k, v in W.items()} | dict(elig=el[keep], mkt=mk)

if __name__ == '__main__':
    a = sys.argv[1]; workers = int(sys.argv[3]) if len(sys.argv) > 3 else 5; N = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    if a == 'base':
        import lib
        for n, t in allfive(prep(lib.panel('stock'))).items(): print(n, txt(t))
    elif a == 't1':
        import lib
        for lab, W in (('51-200', lib.panel('mid')), ('201-500', ranks(200, 500))):
            for n, t in allfive(prep(W)).items(): print('T1', lab, n, txt(t), flush=True)
    elif a in ('t2', 't3', 't4'):
        with Pool(workers, init) as p: r = p.map(dict(t2=w2, t3=w3, t4=w4)[a], range(N), chunksize=1)
        pd.DataFrame([(a, i, n, *v) for i, x in enumerate(r) for n, v in x.items()], columns=['test', 'run', 'rule', 'n', 'R']).to_csv(f'research/stress/{a}.csv', index=False); print(a, 'done', len(r))
    elif a == 't5':
        with Pool(workers, init) as p: r = p.map(w5, [(n, *g) for n in NAMES for g in itertools.product(*GRID[n])], chunksize=3)
        pd.DataFrame(r, columns=['rule', 'limit', 'stop', 'hold', 'n', 'R']).to_csv('research/stress/t5.csv', index=False); print('t5 done', len(r))
    elif a == 't67':
        W = second('US'); print('US to', W['close'].index[-1].date())
        for n, t in allfive(prep(W), '2026-03-12').items(): print('T6', n, txt(t))
        W = second('ASX'); print('ASX', W['close'].shape, W['close'].index[0].date(), W['close'].index[-1].date())
        for n, t in allfive(prep(W), '2024-10-01').items(): print('T7', n, txt(t))
