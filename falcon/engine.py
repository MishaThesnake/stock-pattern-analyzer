"""Event-driven daily backtest. One Position class is shared by the backtest and the live journal.

Assumptions: market orders fill at the next open; if a bar touches both stop and target, the stop is taken first;
gaps through a stop fill at the open; indicator exits are decided on the close and filled at the next open.
"""
import numpy as np, pandas as pd

# spread is the FULL spread in % of price and is an ASSUMPTION; commission and swap come from ftmo.com (2026-12-20).
COST = {'stock': dict(spread=.10, comm=.004, swap=8.5), 'index': dict(spread=.02, comm=0, swap=8.5),
        'metal': dict(spread=.03, comm=.0014, swap=9.5), 'crypto': dict(spread=.10, comm=.065, swap=30.)}
KEYS = ('open', 'high', 'low', 'close', 'ma5', 'ma10', 'ma25', 'ma50', 'atr')

class Position:
    def __init__(s, sym, cls, strat, date, entry, stop, units=1., grade=0, mult=1., trail_always=False):
        s.sym, s.cls, s.strat, s.date, s.entry, s.stop = sym, cls, strat, date, entry, stop
        s.r = entry - stop; s.units = s.left = units; s.grade = grade; s.trail_always = trail_always
        s.bars = 0; s.half = s.leave = False; s.maxc = 0.; s.target = s.mid = None; s.last = date; s.close = s.low = entry; s.done = None
        k = COST[cls]; s.side = (k['spread']/2 + k['comm'])/100*mult; s.night = k['swap']/100/365*mult
        s.cash = -entry*units*s.side                     # realised P/L so far, after costs
    def sell(s, q, px): s.cash += q*(px - s.entry) - q*px*s.side; s.left -= q
    def finish(s, date, px, why): s.sell(s.left, px); s.done, s.exit, s.why = date, px, why
    @property
    def R(s): return s.cash/(s.units*s.r)
    def value(s, px): return s.cash + s.left*(px - s.entry)
    def step(s, date, b, entry_bar=False, limit=False):
        s.cash -= s.left*s.close*s.night*(date - s.last).days; s.last = date
        s.low = min(b['low'], b['close'])
        if s.leave and not entry_bar: return s.finish(date, b['open'], s.leave)
        if b['low'] <= s.stop:
            s.low = px = s.stop if entry_bar else min(b['open'], s.stop)
            return s.finish(date, px, 'stop' if s.stop < s.entry else 'breakeven')
        s.low = max(s.low, s.stop); s.bars += 1; s.close = b['close']; up = (b['high'] - s.entry)/s.r
        if limit: up = 0                                  # the high may have come before a limit fill
        if s.target:                                      # fixed stop and target, 30-bar limit
            if s.mid and not s.half and b['high'] >= s.mid and not limit: s.sell(s.units/2, s.mid if entry_bar else max(b['open'], s.mid)); s.half = True
            if b['high'] >= s.target and not limit: return s.finish(date, s.target if entry_bar else max(b['open'], s.target), 'target')
            if s.bars >= 30: s.leave = 'time'
        elif s.strat in ('trend', 'random'):
            t = s.entry + 3*s.r
            if not s.half and up >= 3: s.sell(s.units/2, t if entry_bar else max(b['open'], t)); s.half = True
            if up >= 2: s.stop = max(s.stop, s.entry)
            s.maxc = max(s.maxc, (b['close'] - s.entry)/s.r)
            if (s.half or s.trail_always) and b['close'] < b['ma10' if s.maxc >= 6 else 'ma50']: s.leave = 'trail'
        elif s.strat == 'rsi2dip':
            if b['close'] > b['ma5']: s.leave = 'above 5MA'
            elif s.bars >= 10: s.leave = 'time'
        elif b['close'] > b['ma25']: s.leave = 'above 25MA'
        elif s.bars >= 20: s.leave = 'time'

def order(strat, f):
    """Order terms fixed at the signal close: (limit price or None, stop distance as a function of entry)."""
    a = f['atr']
    if strat == 'rsi2dip': return f['close'] - .5*a, lambda e: 2.5*a
    if strat == 'kote': return None, lambda e: 2.5*a
    return None, lambda e: min(.08*e, 2*a)

class Book:
    """Numpy view of one instrument."""
    def __init__(s, sym, cls, f):
        s.sym, s.cls, s.f = sym, cls, f; s.idx = {d: i for i, d in enumerate(f.index)}
        s.a = {k: f[k].to_numpy(float) for k in f if k in KEYS or k[:2] in ('s_', 't_', 'm_', 'r_')}
    def bar(s, i): return {k: v[i] for k, v in s.a.items()}

def signals(books, strats, rng=None):
    """{signal date: [(score, sym, strat, row)]}. 'random' = same number of entries on random template days."""
    out = {}
    for b in books.values():
        for st in strats.get(b.cls, ()):
            if st == 'random':
                pool = np.flatnonzero(b.f.template); n = int(b.f.trend.sum())
                rows = rng.choice(pool, min(n, len(pool)), replace=False) if n else []; g = b.f.g_trend.to_numpy()
            else: rows = np.flatnonzero(b.f[st]); g = b.f['g_'+st].to_numpy()
            for i in rows: out.setdefault(b.f.index[i], []).append((float(g[i]), b.sym, st, int(i)))
    for v in out.values(): v.sort(key=lambda x: (-x[0], x[1], x[2]))
    return out

def run(books, sig, start, end, risk=.01, max_open=8, mult=1., half=('crypto',), trail_always=False, halt=None, dates=None):
    """halt(eq_close, eq_low, day_start_balance) -> truthy ends the run. Returns (equity frame, trades)."""
    if dates is None: dates = sorted(set().union(*[b.idx for b in books.values()]))
    bal, eq, pos, pend, trades, curve, res = 1., 1., [], [], [], [], None
    for d in dates:
        if d < start: continue
        if d > end: break
        day0 = max(bal, eq); low_realised = 0.
        for p in pos:
            b = books[p.sym]; i = b.idx.get(d)
            if i is not None: p.step(d, b.bar(i))
            else: p.low = p.close
        keep = []
        for g, sym, st, i in pend:
            b = books[sym]; j = b.idx.get(d)
            if j is None: keep.append((g, sym, st, i)) if (d - b.f.index[i]).days < 6 else None; continue
            live = [p for p in pos if not p.done]
            if len(live) >= max_open or any(p.sym == sym for p in live): continue
            fb = b.bar(i); lim, dist = order(st, fb); bar = b.bar(j); e = bar['open'] if lim is None else min(bar['open'], lim)
            if lim is not None and bar['low'] > lim: continue
            x = st[2:] if st.startswith('v_') else None
            r = dist(e) if not x else e - fb['s_'+x]
            if x:
                tgt = min(fb['t_'+x], e + 2*r) if fb['r_'+x] else fb['t_'+x]
                if not tgt > e: continue
            if not (r > 0 and r < e): continue
            u = risk*eq*(.5 if b.cls in half else 1)/r
            p = Position(sym, b.cls, st, d, e, e - r, u, g, mult, trail_always)
            if x: p.target, p.mid = tgt, (fb['m_'+x] if fb['m_'+x] > e else None)
            p.step(d, bar, True, lim is not None and bar['open'] > lim); pos.append(p)
        pend = keep + sig.get(d, [])
        low = bal + sum(p.cash if p.done else p.value(p.low) for p in pos)
        for p in [p for p in pos if p.done]: bal += p.cash; trades.append(p); pos.remove(p)
        eq = bal + sum(p.value(p.close) for p in pos); low = min(low, eq)
        curve.append((d, eq, low, len(pos)))
        if halt and (res := halt(eq, low, day0)): break
    c = pd.DataFrame(curve, columns=['date', 'equity', 'low', 'open']).set_index('date'); c.attrs['result'] = res
    t = pd.DataFrame([dict(sym=p.sym, cls=p.cls, strat=p.strat, entry_date=p.date, exit_date=p.done, entry=p.entry, stop0=p.entry-p.r,
                           exit=p.exit, why=p.why, R=p.R, grade=p.grade) for p in trades],
                     columns='sym cls strat entry_date exit_date entry stop0 exit why R grade'.split())
    return c, t

def stats(c, t):
    yrs = max((c.index[-1]-c.index[0]).days/365.25, .01)
    return dict(trades=len(t), per_week=round(len(t)/yrs/52.18, 2), win=round(100*(t.R > 0).mean(), 1), avgR=round(t.R.mean(), 3),
                pct_yr=round(100*(c.equity.iloc[-1]**(1/yrs)-1), 1), maxdd=round(100*(c.low/c.equity.cummax()-1).min(), 1))
