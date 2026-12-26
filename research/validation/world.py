"""Prices and market lines by class, one frame per market, with the days on which it could be traded."""
import pathlib, sys
from engine import *
import signals as X
OUT = pathlib.Path('data/cache/val'); OUT.mkdir(parents=True, exist_ok=True); T = pd.Timestamp
START = dict(stock='2005-01-03', metal='2005-01-03', index='2005-01-03', crypto='2018-01-01'); HALF = dict(stock='2016-01-01', metal='2016-01-01', index='2016-01-01', crypto='2022-07-01')
FT_METAL = ('XAUUSD', 'XAGUSD', 'XPTUSD')

def strength():
    """Falcon's strength rank, among all liquid US shares of that day."""
    p = OUT/'rs.parquet'
    if p.exists(): return pd.read_parquet(p)
    import lib; keep = lib.panel('stock')['close'].columns; d = lib.fill(pd.read_parquet('data/cache/us_all.parquet', columns=['ticker', 'date', 'open', 'high', 'low', 'close', 'volume'])); d = d[~d.ticker.isin(lib.ETF)]; C = d.pivot(index='date', columns='ticker', values='close').astype('float32'); V = d.assign(x=d.close*d.volume).pivot(index='date', columns='ticker', values='x').rolling(60, min_periods=20).mean()
    r = lambda n: C.pct_change(n, fill_method=None); s = (.4*r(63) + .2*r(126) + .2*r(189) + .2*r(252)).where(V >= 5e6).rank(axis=1, pct=True)[keep]; s.to_parquet(p); return s

def load(cls, flip=False):
    """{market: frame with atr, averages, rs, elig, rank}, market line, closes. flip: prices turned upside down (1/p) for shorts."""
    import lib
    if cls == 'stock': W = lib.panel('stock'); names = list(W['close']); F = {s: pd.DataFrame({k: W[k][s] for k in ('open', 'high', 'low', 'close', 'volume')}).dropna(subset=['close']) for s in names}; el, line, rs = W['elig'], W['mkt'], strength()
    elif cls == 'crypto': W = lib.panel('crypto'); names = list(W['close']); F = {s: pd.DataFrame({k: W[k][s] for k in ('open', 'high', 'low', 'close', 'volume')}).dropna(subset=['close']) for s in names}; el, line, rs = W['elig'], W['mkt'], None
    else: from falcon import data; w = data.stooq(); names = FT_METAL if cls == 'metal' else data.INDICES; F = {s: w[s][['open', 'high', 'low', 'close', 'volume']].copy() for s in names}; el = rs = None; line = w['XAUUSD' if cls == 'metal' else 'US100'].close
    out = {}
    for s, d in F.items():
        if len(d) < 260: continue
        d['elig'] = True if el is None else el[s].reindex(d.index).fillna(False).astype(bool); d['rs'] = np.nan if rs is None else rs[s].reindex(d.index); d['rank'] = d.close/d.close.shift(126) - 1
        if flip: d['open'], d['close'], d['high'], d['low'] = 1/d.open, 1/d.close, 1/d.low, 1/d.high; d['rs'] = 1 - d.rs; d['rank'] = -d['rank']
        d['atr'] = X.atr(d)
        for n in (50, 150, 200): d[f'm{n}'] = d.close.rolling(n).mean()
        out[s] = d
    return out, line, pd.DataFrame({s: d.close if not flip else 1/d.close for s, d in out.items()}).sort_index()

def bars(d, flip=False):
    """Arrays for the engine. flip: the 1/p frame becomes mirrored real prices (-p)."""
    g = (lambda x: x.to_numpy(float)) if not flip else (lambda x: -1/x.to_numpy(float)); b = {k: g(d[c]) for k, c in zip('ohlc', ('open', 'high', 'low', 'close'))}
    b['a'] = d.atr.to_numpy(float) if not flip else (d.atr/d.close**2).to_numpy(float); b['day'] = d.index.values.astype('datetime64[D]').astype(np.int64); return b
def turn(p, d):
    """Settings worked out on 1/p, changed to mirrored prices."""
    q = dict(p); f = lambda v: -1/np.where(np.asarray(v, float) == 0, np.nan, np.asarray(v, float))
    for k in ('lim', 'sabs', 'mid', 'X', 'Tr', 'Tr2'):
        if k in q: q[k] = f(q[k])
    if 'sdist' in q: q['sdist'] = np.asarray(q['sdist'], float)/d.close.to_numpy()**2
    if 'tabs' in q: v = np.asarray(q['tabs'], float); q['tabs'] = np.where(np.isinf(v), np.inf, f(v))
    return q
def regimes(line):
    """The market line's state each day."""
    r = np.log(line).diff(); m = np.log(line/line.shift(100))/(r.rolling(250, min_periods=120).std()*10); v = r.rolling(20).std(); return pd.DataFrame(dict(trend=np.where(m > .5, 'bull', np.where(m < -.5, 'bear', 'sideways')), vol=np.where(v > v.rolling(504, min_periods=250).median(), 'high', 'low'), up=(line > line.rolling(200).mean()).astype(float)), line.index)[m.notna()]
