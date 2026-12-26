"""70% wins with a runner on crypto and metals. Usage: python research/stress/team_kotegawa.py   (prints only)

WRITTEN BEFORE ANY RESULT.
Entries (long, daily, next open; all made money in earlier project tests, so they are already seen):
  crypto: TREND (7 rules, Bitcoin above 50-day), BOLL (Bollinger breakout), TURTLE (20-day breakout), PULL (20 EMA pullback)
  metals: TREND (6 rules), MACD (cross above 200-day), PULL, BOLL
Crypto coins: the 30 most traded by 20-day volume on each past day, delisted included (no survivor hindsight). Metals: gold, silver, platinum.
Exits, 12: sell f (2/3, 4/5) at +x R (0.3, 0.4, 0.5); the rest has its stop at entry from the next day, no trail or 3 ATR under the
highest close, out after 60 bars. Until the first sale the entry's own stop and exit apply. Stop and target same day = stop.
Costs: falcon.engine.COST (spread assumed, FTMO commission, swap per calendar night: crypto 30%/yr, metals 9.5%).
Win = whole trade above zero after costs. One open trade per market and entry.
Split: crypto choose 2018-01..2022-06, check 2022-07..now. Metals choose 2006..2015, check 2016..now.
Choice (choosing period only): highest average R among versions with 70%+ wins; if none, the highest win rate (and that entry fails).
PASS, all needed: (1) check period 70%+ wins and average R above 0; (2) 70%+ wins version found when choosing; (3) check average R above 0
at 2x costs; (4) beats random uptrend entries with the same stop and exits in 95% of month redraws, both periods together;
(5) 30+ check trades; (6) runner sold at +2R or more in 1 of 20 check trades; (7) one trade a week or more in that market in the check
period, the passing entries pooled, at most 5 open.
"""
import sys, time; sys.path.insert(0, '.')
import numpy as np, pandas as pd
import survey, survey_check as S
from falcon import data, trend as TR
from falcon.engine import COST
from falcon.strategies import features
T = pd.Timestamp; T0 = time.time()
VAR = [(x, f, tr) for x in (.3, .4, .5) for f in (2/3, .8) for tr in (0., 3.)]
SPLIT = {'crypto': (T('2018-01-01'), T('2022-07-01'), T('2026-12-31')), 'metal': (T('2006-01-01'), T('2016-01-01'), T('2026-12-31'))}
NAMES = {'crypto': ('TREND', 'BOLL', 'TURTLE', 'PULL'), 'metal': ('TREND', 'MACD', 'PULL', 'BOLL')}

class Mk:
    """One market: prices, and per entry (signal, random pool, stop distance, own-exit flags, own target level, max bars)."""
    def __init__(s, sym, d, cls, btc, member):
        s.sym = sym; s.o, s.h, s.l, s.c = (d[k].to_numpy(float).tolist() for k in data.COLS[:4]); s.date = d.index
        s.day = ((d.index - T('1970-01-01')).days).to_numpy().tolist()
        f = features(d, cls); c, pc = f.close, f.close.shift(); tr = pd.concat([f.high-f.low, (f.high-pc).abs(), (f.low-pc).abs()], axis=1).max(axis=1)
        a20 = tr.rolling(20).mean(); s.a14 = f.atr.to_numpy().tolist(); st = survey.setups(d)
        mem = np.ones(len(d), bool) if member is None else member.reindex(d.index).fillna(False).to_numpy(bool)
        ok = np.ones(len(d), bool) if btc is None else btc.reindex(d.index, method='ffill').fillna(False).to_numpy(bool)
        no = np.zeros(len(d), bool); s.E = {}
        trendstop = np.minimum(.08*c, 2*f.atr).to_numpy()            # distance known at the signal close
        s.E['TREND'] = (f.trend.to_numpy(bool) & ok & mem, f.template.to_numpy(bool) & ok & mem, ('d', trendstop), no, None, 250)
        for n, key, k in (('BOLL', 'Bollinger breakout', 2.5), ('TURTLE', 'Turtle 20-day breakout', 2.), ('MACD', 'MACD cross above 200-day', 2.5)):
            en, ex, _, mb, p = st[key]; s.E[n] = (en & mem, p & mem, ('d', (k*a20).to_numpy()), ex, None, mb)
        # 20 EMA pullback: falcon/velotrade.py signal; its stop and target formula is applied to random days too
        from falcon import velotrade
        v = velotrade.add(f.copy()); h = f.high; ph = h.shift().rolling(19).max(); tgt = ph.where(ph > c + .5*f.atr, np.inf)
        stop = f.low.rolling(5).min() - .1*f.atr
        up = (c > f.ma200).to_numpy(bool)
        s.E['PULL'] = (v['v_pullback'].to_numpy(bool) & mem, up & mem, ('s', stop.to_numpy()), no, tgt.to_numpy().tolist(), 30)
        s.E = {n: (a, b, (q[0], q[1].tolist()), ex.tolist(), tg, mb) for n, (a, b, q, ex, tg, mb) in s.E.items()}

def one(m, ent, v, i, side, night):
    """Signal on bar i. Returns (R, exit bar, runner R or nan) or None."""
    _, _, (kind, q), leave, tgt, maxb = m.E[ent]; j = i + 1; n = len(m.c)
    if j >= n: return None
    o = m.o[j]; r = q[i] if kind == 'd' else o - q[i]
    if not (r > 0 and r < o): return None
    x, frac, trail = v; a = m.a14[i]; stop = o - r; first = o + x*r; left = 1.; tot = 0.; top = o; bars = 0; go = False
    own = None
    if tgt is not None:
        own = min(tgt[i], o + 2*r)
        if not own > o: return None
    def pay(px, d): return (px - o - side*(px + o) - night*o*(m.day[d] - m.day[j]))/r
    d = j
    while True:
        if go: px = m.o[d]; break
        if m.l[d] <= stop: px = stop if d == j else min(m.o[d], stop); break
        if left == 1.:
            h = m.h[d]
            if own is not None and own <= first and h >= own: px = max(own, m.o[d]) if d > j else own; break
            if h >= first:
                p = max(first, m.o[d]) if d > j else first; tot = frac*pay(p, d); left = 1. - frac; stop = o
        bars += 1; top = max(top, m.c[d])
        if left == 1.: go = leave[d] or bars >= maxb
        else:
            if trail and a == a: stop = max(stop, top - trail*a)
            go = bars >= 60
        if d == n - 1: px = m.c[d]; break
        d += 1
    y = pay(px, d)
    return tot + left*y, d, (y if left < 1. else np.nan)

def trades(M, cls, ent, v, lo, hi, pool=False, mult=1.):
    k = COST[cls]; side, night = (k['spread']/2 + k['comm'])/100*mult, k['swap']/100/365*mult; out = []
    for m in M:
        mask = m.E[ent][1 if pool else 0]; a, b = m.date.searchsorted(lo), m.date.searchsorted(hi); busy = -1
        for i in np.flatnonzero(mask[a:b]) + a:
            if not pool and i < busy: continue
            t = one(m, ent, v, int(i), side, night)
            if t is None: continue
            R, z, rr = t; busy = z; out.append((m.sym, ent, m.date[i+1], m.date[z], R, rr))
    return pd.DataFrame(out, columns=['sym', 'ent', 'day', 'out', 'R', 'RR'])

def show(t, lo, hi):
    if not len(t): return '    0 trades'
    w = (min(hi, T('2026-12-25')) - lo).days/7
    return f'{len(t):4d} trades {len(t)/w:4.2f}/wk {100*(t.R > 0).mean():3.0f}% wins {t.R.mean():+.3f}R, runner 2R+ {100*(t.RR >= 2).mean():4.1f}%'

def versus(t, p, rng):
    mo = lambda s: s.dt.year*12 + s.dt.month; mt, mp = mo(t.day), mo(p.day); u0 = min(mt.min(), mp.min()); n = max(mt.max(), mp.max()) - u0 + 1
    g = lambda m, r: (np.bincount(m - u0, r, n), np.bincount(m - u0, minlength=n)); a, b = g(mt.to_numpy(), t.R.to_numpy()), g(mp.to_numpy(), p.R.to_numpy())
    q = rng.integers(0, n, (4000, n)); d = a[0][q].sum(1)/np.maximum(a[1][q].sum(1), 1) - b[0][q].sum(1)/np.maximum(b[1][q].sum(1), 1)
    return 100*(d > 0).mean()

def pooled(t, cap=5):
    live = []; keep = []
    for i, x in enumerate(t.sort_values(['day', 'ent', 'sym']).itertuples()):
        live = [z for z in live if z[1] > x.day]
        if len(live) < cap and all(z[0] != x.sym for z in live): live.append((x.sym, x.out)); keep.append(x.Index)
    return t.loc[keep]

def run(cls, M, label=''):
    A, B, Z = SPLIT[cls]; rng = np.random.default_rng(7); passed = []; chosen = []
    print(f'\n=== {cls}: choose {A.date()}..{B.date()}, check {B.date()}..end ===')
    for ent in NAMES[cls]:
        rows = []
        for v in VAR:
            t = trades(M, cls, ent, v, A, B); rows.append((v, 100*(t.R > 0).mean(), t.R.mean(), len(t)))
        good = [r for r in rows if r[1] >= 70]; r = max(good, key=lambda r: r[2]) if good else max(rows, key=lambda r: r[1]); v = r[0]
        a, b = trades(M, cls, ent, v, A, B), trades(M, cls, ent, v, B, Z); b2 = trades(M, cls, ent, v, B, Z, mult=2.)
        both = pd.concat([a, b]); p = trades(M, cls, ent, v, A, Z, pool=True); beat = versus(both, p, rng); pb = p[p.day >= B]; pa = p[p.day < B]
        print(f'{ent}: {len(good)}/12 reach 70% when choosing; chosen sell {v[1]:.2f} at +{v[0]}R, trail {v[2]:.0f}\n  choose {show(a, A, B)}\n  check  {show(b, B, Z)} | 2x costs {b2.R.mean():+.3f}R\n'
              f'  random choose {100*(pa.R > 0).mean():.0f}% {pa.R.mean():+.3f}R, check {100*(pb.R > 0).mean():.0f}% {pb.R.mean():+.3f}R; ours better in {beat:.0f}% of redraws')
        marks = [(b.R > 0).mean() >= .7 and b.R.mean() > 0, bool(good), b2.R.mean() > 0, beat >= 95, len(b) >= 30, (b.RR >= 2).mean() >= .05]
        print('  marks 1-6: ' + ' '.join('Y' if m else 'n' for m in marks))
        chosen.append((ent, v, b))
        if all(marks): passed.append(b)
    for lab, ts in (('all four entries', [b for *_, b in chosen]), ('passing entries', passed)):
        if ts:
            t = pooled(pd.concat(ts, ignore_index=True)); print(f'pooled check, {lab}, max 5 open: {show(t, B, Z)}')
    return chosen

if __name__ == '__main__':
    old = data.crypto(False); w = {**old, **S.unseen()}
    vol = pd.DataFrame({s: (d.close*d.volume).rolling(20, min_periods=20).mean() for s, d in w.items()}); mem = vol.rank(axis=1, ascending=False).le(30)
    btc = TR.up('crypto', w['BTCUSD'].close)
    C = [Mk(s, d, 'crypto', btc, mem[s]) for s, d in w.items() if mem[s].any()]
    print(f'crypto coins ever in the top 30: {len(C)}, loaded in {time.time()-T0:.0f}s')
    ch = run('crypto', C)
    F = [Mk(s, old[s], 'crypto', btc, None) for s in old]
    print("\nfor comparison, today's FTMO coins (hindsight), check period:")
    for ent, v, _ in ch: A, B, Z = SPLIT['crypto']; print(f'  {ent:7s}{show(trades(F, "crypto", ent, v, B, Z), B, Z)}')
    met = data.stooq('1970-01-01'); G = [Mk(s, met[s], 'metal', None, None) for s in data.METALS]
    ch = run('metal', G)
    print('\nmetals before 2006 (old data, extra look; weak highs and lows):')
    H = {s: met[s][:'2005-12-31'] for s in data.METALS}; H = {s: d[(d.high > d.low).rolling(50).mean() > .9] for s, d in H.items()}
    H = [Mk(s, d, 'metal', None, None) for s, d in H.items() if len(d) > 1000]
    for ent, v, _ in ch: a = min(m.date[0] for m in H); print(f'  {ent:7s}{show(trades(H, "metal", ent, v, a, T("2006-01-01")), a, T("2006-01-01"))}')
    print(f'{time.time()-T0:.0f}s')
