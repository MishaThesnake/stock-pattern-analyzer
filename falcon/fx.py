"""The owner's four-strategy manual as exact rules, for 4-hour and daily bars built from OANDA hourly prices.

Only LONG rules are written. Shorts use the same code on mirrored prices (p -> -p), so both sides follow identical rules.
Everything on bar t uses bars up to and including t; market orders fill at the next open. If stop and target fall in one bar, the stop counts.
The trading day ends at 17:00 New York."""
import numpy as np, pandas as pd
from .data import RAW

# spread in % of price: ASSUMED. comm ($5 a lot, round trip) and swaps (points a day, long and short) are from ftmo.com, 2026-12-20 (knowledge/ftmo_fx.csv); see costs() in manual4.py.
SPREAD = {'XAUUSD': .03, 'EURUSD': .010, 'GBPUSD': .012, 'USDJPY': .012}; OTHER = .02
MAXBARS = {'4H': 180, 'D': 60}

def hourly(sym):
    h = pd.read_parquet(RAW/f'oanda_{sym}_60.parquet'); h.index = pd.to_datetime(h.time, unit='s', utc=True); h = h[~h.index.duplicated()].sort_index()[['open', 'high', 'low', 'close']]
    return h[h.index >= ('2006-04-01' if sym == 'XAUUSD' else '2005-01-03')]

def bars(h, tf):
    """tf: 4H, D or W. Index = the moment the bar is complete (naive New York time)."""
    t = h.index.tz_convert('America/New_York').tz_localize(None) + pd.Timedelta(hours=7); day = t.normalize()          # shifted clock: the day runs 00:00 to 24:00
    k = {'4H': day + pd.to_timedelta(t.hour//4*4 + 4, unit='h'), 'D': day + pd.Timedelta(days=1), 'W': day - pd.to_timedelta(day.dayofweek, unit='D') + pd.Timedelta(days=5)}[tf]
    d = h.groupby(k).agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'), close=('close', 'last'), n=('close', 'size')); d.index.name = None
    return d[d.n >= {'4H': 1, 'D': 6, 'W': 24}[tf]].drop(columns='n')

def mirror(d): return pd.DataFrame(dict(open=-d.open, high=-d.low, low=-d.high, close=-d.close), d.index)

def atr(d, n=14):
    pc = d.close.shift(); return pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1).rolling(n).mean()

def adx(d, n=14):
    up, dn = d.high.diff(), -d.low.diff(); p, m = up.where((up > dn) & (up > 0), 0.), dn.where((dn > up) & (dn > 0), 0.); e = lambda x: x.ewm(alpha=1/n, adjust=False).mean(); a = e(atr(d, 1))
    P, M = 100*e(p)/a, 100*e(m)/a; return e(100*(P - M).abs()/(P + M).replace(0, np.nan)), P > M

def rsi(c, n=14):
    d = c.diff(); u, w = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean(); return 100 - 100/(1 + u/w.replace(0, 1e-12))

def swings(d, k):
    """Last two confirmed swing highs and lows known at each bar. A swing needs k lower highs (or higher lows) on both sides, so it is known k bars later."""
    n = len(d); out = {}
    for name, x, s in (('h', d.high, 1), ('l', d.low, -1)):
        v = (x*s).to_numpy(); m = pd.Series(v).rolling(2*k + 1, center=True).max().to_numpy(); i = np.flatnonzero(v == m); i = i[i + k < n]
        p1, i1, p2 = (np.full(n, np.nan) for _ in range(3)); p1[i + k], i1[i + k] = v[i]*s, i; p2[i[1:] + k] = v[i[:-1]]*s
        for key, a in ((name + '1', p1), (name + 'i', i1), (name + '2', p2)): out[key] = pd.Series(a, d.index).ffill()
    return pd.DataFrame(out)

def past(x, n): return x.shift().rolling(n)
def recent(b, n): return b.astype(float).rolling(n, min_periods=1).max() > 0
def reject(d):
    """Rejection candle (long lower tail, close in the top 40%) or bullish engulfing."""
    r = (d.high - d.low).replace(0, np.nan); tail = (np.minimum(d.open, d.close) - d.low)/r; o, c = d.open.shift(), d.close.shift()
    return ((tail >= .5) & ((d.close - d.low)/r >= .6)) | ((d.close > d.open) & (c < o) & (d.close > o) & (d.open <= c))

class Frame:
    """One market, one side, one timeframe, with the daily and weekly facts known at each bar's close."""
    def __init__(s, h, tf, short):
        g = lambda t: mirror(bars(h, t)) if short else bars(h, t); s.d = d = g(tf); D, W = g('D'), g('W'); s.tf, s.short = tf, short
        s.o, s.h, s.l, s.c = (d[k].to_numpy() for k in ('open', 'high', 'low', 'close')); s.atr = atr(d); s.A = s.atr.to_numpy(); s.days = d.index.to_numpy().astype('datetime64[s]').astype(float)/86400
        w = swings(D, 3); up = (w.h1 > w.h2) & (w.l1 > w.l2) & (D.close > w.l1); a = atr(D); leg = np.where(w.li < w.hi, w.l1, w.l2); big = (D.close - D.open) > 1.5*a.shift()
        F = pd.DataFrame(dict(up=up.astype(float), hi=w.h1, broken=w.h2, leg=leg, atr=a, ema20=D.close.ewm(span=20, adjust=False).mean(), ema50=D.close.ewm(span=50, adjust=False).mean(), dz_hi=D.open.where(big).ffill(limit=60), dz_lo=D.low.where(big).ffill(limit=60)))
        s.D = F.reindex(d.index, method='ffill'); s.W = (W.close > W.close.ewm(span=20, adjust=False).mean()).astype(float).reindex(d.index, method='ffill').fillna(0) > 0
        s.up = s.D.up.fillna(0) > 0; s.sw2 = swings(d, 2); s.sw1 = swings(d, 1); s.sw3 = swings(d, 3); s.trail = s.sw3.l1.to_numpy()

# Each strategy yields (config name parts, orders). orders: arrays t (signal bar), kind ('open' market, 'limit', 'stop'), price, stop, target, life (bars an order waits), dyn (exit when close >= this series)
def pack(f, m, stop, price=None, kind='open', life=1, tgt=None, dyn=None):
    t = np.flatnonzero(np.asarray(m, bool)); a = lambda x: None if x is None else np.asarray(x, float)
    return dict(t=t, kind=kind, price=None if price is None else a(price)[t], stop=a(stop)[t], tgt=None if tgt is None else a(tgt)[t], life=life, dyn=a(dyn))

def trend_pullback(f):
    d, D, A = f.d, f.D, f.atr; low = d.low.rolling(10).min(); pulled = (d.high.rolling(60).max() - low) >= D.atr; x = {}
    near = lambda L: (low <= L + .25*D.atr) & (low >= L - .75*D.atr); span = D.hi - D.leg
    lev = {'any pullback': pulled, '20 EMA': near(D.ema20), '50 EMA': near(D.ema50), 'broken swing high': near(D.broken), 'Fib 38-62%': (span > 0) & (low <= D.hi - .382*span) & (low >= D.hi - .618*span), 'demand zone': (low <= D.dz_hi) & (low >= D.dz_lo)}
    brk = (d.close > f.sw2.h1) & (d.close.shift() <= f.sw2.h1); rej = reject(d) & (d.low <= low + .25*A)
    for wk, g in (('daily trend', f.up), ('daily + weekly trend', f.up & f.W)):
        for n, z in lev.items():
            z = z & pulled & g; st = low - .25*A
            x[n, 'rejection candle', wk] = pack(f, z & rej, st, tgt=D.hi); x[n, 'structure break', wk] = pack(f, z & brk, st, tgt=D.hi); x[n, 'retest of break', wk] = pack(f, z & brk, st, f.sw2.h1, 'limit', 12, D.hi)
    x['none', 'BASELINE breakout', 'daily trend'] = pack(f, f.up & (d.close > D.hi) & (d.close.shift() <= D.hi), d.close - 2*D.atr); return x

def breakout(f):
    d, A = f.d, f.atr; x = {}; r = (d.high - d.low).replace(0, np.nan)
    for N, tight, loose in ((30, 5, 8), (60, 7, 11)):
        hi, lo = d.high.rolling(N).max(), d.low.rolling(N).min(); touch = lambda q: q.astype(float).rolling(N).sum() >= 2
        edges = touch(d.high >= hi - .5*A) & touch(d.low <= lo + .5*A)
        for wn, w in (('tight range', tight), ('wide range', loose)):
            ok = (hi - lo <= w*A) & edges; H, L, ok1 = hi.shift(), lo.shift(), ok.shift(fill_value=False); b = ok1 & (d.close > H) & (d.close.shift() <= H); strong = ((d.close - d.low)/r >= .67) & (d.close - d.open >= .8*A)
            Hb = H.where(b).ffill(limit=12); Lb = L.where(b).ffill(limit=12); since = recent(b.shift(fill_value=False), 12); back = since & (d.low <= Hb + .25*A) & (d.close > Hb) & (d.close > d.open) & (d.low >= Hb - 1*A)
            for fn, g in (('no filter', True), ('daily trend', f.up)):
                k = (f'{N} bars', wn, fn); m = lambda e: (e, *k)
                x[m('intrabar break')] = pack(f, ok & g, hi - A, hi, 'stop', 1, hi + (hi - lo)); x[m('close beyond')] = pack(f, b & g, H - A, tgt=H + (H - L)); x[m('strong close')] = pack(f, b & strong & g, H - A, tgt=H + (H - L))
                x[m('retest')] = pack(f, b & g, H - A, H, 'limit', 12, H + (H - L)); x[m('retest + candle')] = pack(f, back & g, d.low.rolling(3).min() - .25*A, tgt=Hb + (Hb - Lb))
    return x

def mean_reversion(f):
    d, A = f.d, f.atr; m = d.close.rolling(20).mean(); sd = d.close.rolling(20).std(ddof=0); z = (d.close - m)/sd; ax, _ = adx(d); x = {}; low = d.low.rolling(10).min()
    ext = {'Bollinger 2 SD': z < -2, 'z-score 2.5': z < -2.5, 'RSI under 30': rsi(d.close) < 30, '2.5 ATR from mean': (m - d.close)/A > 2.5}; reg = {'any regime': True, 'ADX under 20': ax < 20, 'flat average': (m - m.shift(10)).abs() < .5*A}
    brk = (d.close > f.sw2.h1) & (d.close.shift() <= f.sw2.h1) & (d.close < m)
    for en, e in ext.items():
        for rn, g in reg.items():
            e1 = e.shift(fill_value=False); s = low - .5*A; go = lambda q, st: pack(f, q & g & (d.close < m), st, tgt=m, dyn=m)
            x['at extension', en, rn] = go(e & ~e1, d.low - A); x['back inside', en, rn] = go(~e & e1, s); x['rejection candle', en, rn] = go((e | e1) & reject(d), s); x['structure break', en, rn] = go(recent(e, 10) & brk, s)
    return x

def momentum(f):
    d, A = f.d, f.atr; n = len(d); ax, pos = adx(d); x = {}; newhi = d.high >= d.high.rolling(20).max(); H, L, C, O, a = f.h, f.l, f.c, f.o, f.A
    for iname, imp in (('4 ATR impulse', newhi & (d.close - d.low.rolling(10).min() >= 4*A)), ('ADX over 25', newhi & (ax > 25) & pos)):
        q = pd.Series(np.where(imp, np.arange(n), np.nan), d.index).ffill(limit=15).fillna(-1).astype(int).to_numpy(); t = np.arange(n); has = q >= 20; age = t - q
        base = d.low.rolling(20).min().to_numpy()[q]; peak = H[q]; lows = np.full(n, np.nan)
        for j in range(1, 16):          # lowest low since the peak bar
            k = has & (age == j); i = t[k]; lows[i] = np.min([L[i - z] for z in range(j)], axis=0)
        depth = (peak - lows)/(peak - base); s1 = f.sw1; brk = (C > s1.h1) & (np.r_[np.nan, C[:-1]] <= s1.h1) & (s1.hi > q); cand = (C > np.r_[np.nan, H[:-1]]) & (C > O)
        mx = past(d.high, 4).max(); box = (C > mx) & ((mx - past(d.low, 4).min()) <= 2*A)
        for dn, lo, hi in (('shallow 15-38%', .15, .38), ('medium 38-62%', .38, .62), ('any 15-62%', .15, .62)):
            g = has & (age >= 2) & (depth >= lo) & (depth <= hi) & (C < peak + .25*a); st = lows - .25*a; tg = lows + (peak - base)
            for en, e, kw in (('structure break', brk, {}), ('directional candle', cand, {}), ('small consolidation break', box, {}), ('retest of break', brk, dict(price=s1.h1, kind='limit', life=12))): x[en, iname, dn] = pack(f, g & np.asarray(e, bool), st, tgt=tg, **kw)
        x['BASELINE impulse entry', iname, 'no pullback'] = pack(f, imp & ~imp.shift(fill_value=False), d.close - 2*A)
    return x

RULES = {'Trend pullback': trend_pullback, 'Breakout and retest': breakout, 'Mean reversion': mean_reversion, 'Momentum pullback': momentum}
EXITS = {'Trend pullback': ('2R', '3R', '4R', 'level', 'ATR trail', 'swing trail', 'half 2R + trail'), 'Breakout and retest': ('2R', '3R', '4R', 'level', 'ATR trail', 'swing trail'),
         'Mean reversion': ('mean', '1R', '2R', 'half mean + 2R'), 'Momentum pullback': ('2R', '3R', '4R', 'level', 'ATR trail', 'swing trail')}
TFS = {'Trend pullback': ('4H',), 'Breakout and retest': ('4H', 'D'), 'Mean reversion': ('4H', 'D'), 'Momentum pullback': ('4H', 'D')}

def leg(f, j, e, s, how, tgt, dyn, M, open_fill):
    """One position from bar j. Returns (exit bar, exit price, filled at that bar's open)."""
    n = min(len(f.c), j + M); h, l, o, c = f.h[j:n], f.l[j:n], f.o[j:n], f.c[j:n]; stop = np.full(n - j, s)
    if how == 'ATR trail': stop[1:] = np.maximum(s, np.maximum.accumulate(c)[:-1] - 5*f.A[j-1])
    elif how == 'swing trail': stop[1:] = np.maximum(s, np.maximum.accumulate(np.nan_to_num(f.trail[j:n-1] - .25*f.A[j-1], nan=-np.inf)))
    a = l <= stop; ia = int(a.argmax()) if a.any() else 10**9; ib = 10**9; tp = None
    if how == 'mean':
        b = c >= dyn[j:n]; ib = int(b.argmax()) + 1 if b.any() else 10**9
        if ib < ia and j + ib < len(f.c): return j + ib, f.o[j + ib], True
    elif how[-1] == 'R' or how == 'level':
        tp = tgt if how == 'level' else e + float(how[:-1])*(e - s); b = h >= tp
        if not open_fill: b = b.copy(); b[0] = False          # with a resting order the high may have come before the fill
        ib = int(b.argmax()) if b.any() else 10**9
        if ib < ia: return j + ib, max(o[ib], tp) if ib else tp, False
    if ia < 10**9: return j + ia, (min(o[ia], stop[ia]) if ia else stop[0]), False
    return (n, f.o[n], True) if n < len(f.c) else None          # time limit, or still open at the end of the data

def trades(f, q, how, cost):
    """One position at a time. cost: dict(side=%, swap=% a day for this side). Returns rows of (entry bar, exit bar, R, cost in R)."""
    out = []; free = 0; M = MAXBARS[f.tf]; N = len(f.c)
    for i, t in enumerate(q['t']):
        if t < 260 or t + 1 >= N or t < free: continue
        s, a = q['stop'][i], f.A[t]; j = t + 1
        if q['kind'] == 'open': e = f.o[j]
        else:
            p = q['price'][i]; w = np.flatnonzero((f.l[j:j+q['life']] <= p) if q['kind'] == 'limit' else (f.h[j:j+q['life']] >= p))
            if not len(w): continue
            j += int(w[0]); e = min(f.o[j], p) if q['kind'] == 'limit' else max(f.o[j], p)
        r = e - s
        if not (.5*a <= r <= 8*a): continue          # also removes NaN and entries already at the stop
        g = q['tgt'][i] if q['tgt'] is not None else np.nan
        if how == 'level' and not g - e >= r: continue          # less than 1R of room
        if 'mean' in how and not g > e: continue
        legs = {'half 2R + trail': ('2R', 'ATR trail'), 'half mean + 2R': ('mean', '2R')}.get(how, (how,)); x = [leg(f, j, e, s, k, g, q['dyn'], M, q['kind'] == 'open') for k in legs]
        if None in x: break
        R = C = 0.
        for k, px, _ in x: c = (abs(e) + abs(px))*cost['side']/100 + abs(e)*cost['swap']/100*(f.days[min(k, N-1)] - f.days[j]); R += (px - e - c)/r/len(x); C += c/r/len(x)
        z = max(x, key=lambda v: v[0]); out.append((j, z[0], R, C)); free = z[0] if not z[2] else z[0] - 1
    return out
