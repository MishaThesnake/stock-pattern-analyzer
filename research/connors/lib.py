"""Shared tools of the stock desk: panel loader, weekly/daily ranked selection, simulator, summary.

Signals use bars up to and including row t; every order fills at the open of the next row. Stop before time exit; gaps fill at the open.
Build runs see data only up to 2018-12-31 (the loader truncates), so the hold-out cannot leak in.
"""
import csv, pathlib, pickle, sys
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT))
from falcon import data
from stocks17y import ci
T = pd.Timestamp; BUILD = (T('2011-01-03'), T('2018-12-31')); HOLD = (T('2019-01-01'), T('2026-12-18'))
SPREAD, COMM = .10, .004          # % of price: full spread (assumed); commission per side (ftmo_all.csv)

def swaps(last):
    """{ticker: (long, short)} % of price per night, from FTMO swap points and today's price. Never an income."""
    out = {}
    for r in csv.DictReader(open(ROOT/'knowledge/ftmo_all.csv', encoding='utf-8')):
        t = r['code'].replace('.', '-')
        if r['assetClass'] != 'Equities CFD' or t not in last or r['profitCurrency'] != 'USD': continue
        out[t] = [-float(r[k])*10.**-int(r['digits'])/last[t]*100 for k in ('swapLong', 'swapShort')]
    med = np.median([v for v in out.values() if v[0] > 0], axis=0)
    for t, v in out.items():
        if min(v) <= 0: out[t] = list(med)                # AVGO's long swap is listed as income: charge the median
    return out, list(med)

def panel(end=BUILD[1]):
    """dict of T x S arrays cut at `end`, plus index, names, FTMO mask, ten fixed groups of the other stocks."""
    f = HERE/'_panel.pkl'
    if not f.exists():
        raw = data.stocks_long(); ft = sorted(set(data.ftmo_stocks(raw).values())); sw, med = swaps({t: d.close.iloc[-1] for t, d in raw.items()})
        names = ft + sorted(set(raw) - set(ft)); P = {k: pd.DataFrame({t: raw[t][k] for t in names}) for k in data.COLS}
        ok = P['close'].notna().sum(axis=1) > 20; P = {k: v[ok] for k, v in P.items()}
        pickle.dump((P, len(ft), np.array([sw.get(t, med) for t in names])), open(f, 'wb'))
    P, nf, sw = pickle.load(open(f, 'rb')); P = {k: v.loc[:end] for k, v in P.items()}
    P['idx'] = P['close'].index; P['names'] = list(P['close'].columns); P['nf'] = nf; P['sw'] = sw
    g = np.random.default_rng(1).permutation(np.arange(nf, len(sw))); P['groups'] = [np.sort(x) for x in np.array_split(g, 10)]
    return P

def feats(P):
    o, h, l, c, v = (P[k] for k in data.COLS); F = dict(o=o, h=h, l=l, c=c, v=v); pc = c.shift()
    tr = np.fmax(np.fmax(h - l, (h - pc).abs()), (l - pc).abs()); F['atr'] = tr.rolling(20).mean(); F['pc'] = pc
    F['ret'] = c.pct_change(fill_method=None); F['mkt'] = F['ret'].mean(axis=1); m = F['mkt'].add(1).cumprod(); F['up'] = m > m.rolling(200).mean(); F['m'] = m
    F['known'] = c.shift(252).notna() & c.rolling(200).mean().notna() & (F['atr'] > 0)
    d = pd.Series(P['idx'], P['idx']); wk = d.dt.to_period('W'); F['week_end'] = (wk != wk.shift(-1)).to_numpy().copy(); F['week_end'][-1] = False
    F['week'] = pd.PeriodIndex(wk).asi8
    return F

class Sim:
    """Trades one list of stocks. Scores: higher is better, NaN = not eligible. One position per stock at a time."""
    def __init__(s, P, cost=1.):
        s.P = P; s.o, s.h, s.l, s.c = (P[k].to_numpy() for k in data.COLS[:4]); s.idx = P['idx']; s.day = (s.idx - s.idx[0]).days.to_numpy(); s.cost = cost; s.n = len(s.idx)
    def trade(s, i, j, side, k, hold, atr, leave=None, target=None):
        """Signal on row i, entry at the open of the next row. Returns (entry row, exit row, entry, stop, exit, R, cost in R) or None."""
        a = i + 1
        if a >= s.n: return None
        e = s.o[a, j]; w = k*atr[i, j]
        if not (e > 0 and w > 0) or e - side*w <= 0: return None
        st = e - side*w; tg = e + side*target*w if target else None; q = None; bars = 0; go = False
        for x in range(a, s.n):
            op = s.o[x, j]
            if not op > 0: continue                                   # no bar that day
            if x > a and (go or bars >= hold): q, px = x, op; break
            if (s.l[x, j] <= st) if side > 0 else (s.h[x, j] >= st): q, px = x, st if x == a else (min(op, st) if side > 0 else max(op, st)); break
            if tg and ((s.h[x, j] >= tg) if side > 0 else (s.l[x, j] <= tg)): q, px = x, tg if x == a else (max(op, tg) if side > 0 else min(op, tg)); break
            bars += 1; go = leave is not None and bool(leave[x, j]); last = x
        if q is None: q, px = last, s.c[last, j]                      # still open at the end of the data: marked at the last close
        night = s.P['sw'][j, 0 if side > 0 else 1]/100
        cost = s.cost*((e + px)*(SPREAD/2 + COMM)/100 + (e + px)/2*night*(s.day[q] - s.day[a]))
        return a, q, e, st, px, (side*(px - e) - cost)/w, cost/w
    def run(s, legs, cols, span, atr, k, hold, per_day, per_week=99, week=None, leave=None, target=None, rng=None, pool=None):
        """legs = [(side, score T x S)]. Takes the best `per_day` names of each leg on each day, at most `per_week` per leg and week.
        With rng, each pick is replaced by a random name from `pool` on the same day (the strict random baseline)."""
        lo, hi = np.searchsorted(s.idx, span[0]), np.searchsorted(s.idx, span[1], 'right'); out = []; free = {}; used = {}
        for i in range(max(lo - 1, 0), min(hi, s.n) - 1):
            if not (span[0] <= s.idx[i + 1] <= span[1]): continue
            for side, sc in legs:
                row = sc[i, cols]; ok = np.flatnonzero(np.isfinite(row))
                if not len(ok): continue
                order = cols[ok[np.argsort(-row[ok], kind='stable')]]
                want = min(per_day, per_week - used.get((week[i + 1] if week is not None else 0, side), 0)); got = 0
                if rng is not None: want = min(want, len(order)); order = rng.permutation(cols[pool[i, cols]])
                for j in order:
                    if got >= want: break
                    if free.get(j, -1) > i + 1: continue
                    t = s.trade(i, j, side, k, hold, atr, None if leave is None else leave[side], target)
                    if t is None: continue
                    free[j] = t[1]; got += 1; out.append((s.P['names'][j], side, s.idx[t[0]], s.idx[t[1]], *t[2:]))
                if week is not None: used[(week[i + 1], side)] = used.get((week[i + 1], side), 0) + got
        return pd.DataFrame(out, columns=['sym', 'side', 'entry_date', 'exit_date', 'entry', 'stop', 'exit', 'R', 'cost'])
    def rand_days(s, t, cols, span, atr, k, hold, pool, rng, leave=None, target=None):
        """Same number and sides of trades on random stock-days of the period."""
        lo, hi = np.searchsorted(s.idx, span[0]), np.searchsorted(s.idx, span[1], 'right'); ii, jj = np.nonzero(pool[lo:hi - 1][:, cols]); z = rng.choice(len(ii), len(t), replace=False)
        r = [s.trade(lo + ii[q], cols[jj[q]], sd, k, hold, atr, None if leave is None else leave[sd], target) for q, sd in zip(z, t.side)]; return np.mean([x[5] for x in r if x])

def summary(t, span):
    if len(t) < 30: return dict(trades=len(t))
    mid = span[0] + (span[1] - span[0])/2; lo, hi = ci(t); y = (span[1] - span[0]).days/365.25
    return dict(trades=len(t), per_week=round(len(t)/y/52.18, 2), min_year=int(t.groupby(t.entry_date.dt.year).size().min()), win=round(100*(t.R > 0).mean(), 1), avgR=round(t.R.mean(), 3), lo90=lo, hi90=hi,
                avgR_2x=round((t.R - t.cost).mean(), 3), half1=round(t[t.entry_date < mid].R.mean(), 3), half2=round(t[t.entry_date >= mid].R.mean(), 3), costR=round(t.cost.mean(), 3))
