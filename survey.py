"""16 well-known swing strategies at their usual published settings (not tuned), long only, next-open entry, hard stop, FTMO costs.
Usage: python survey.py  (writes reports/survey.csv and reports/survey_unseen.csv)

Pass mark, fixed before looking.  Stage 1: average R above 0 in both halves, 90% range above 0, above 0 at 2x costs, and better than
random days with the same exit, stop and trend filter.  Stage 2, on data not used in stage 1 (other US stocks; metals and indices before
2006; none exists for crypto): 90% range above 0 and above 0 at 2x costs."""
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from falcon import data
from falcon.engine import COST
from falcon.strategies import rs_rank, rsi
from stocks17y import ci
T = pd.Timestamp; END = T('2026-12-18')
SPAN = {'stock': ('2011-01-03', '2018-12-31'), 'metal': ('2006-01-01', '2016-06-30'), 'index': ('2006-01-01', '2016-06-30'), 'crypto': ('2018-01-01', '2022-06-30')}

def setups(d, rs=None):
    """{name: (entry on close, exit on close, stop in ATRs, max bars, trend filter for the random baseline)}"""
    o, h, l, c, v = (d[k] for k in data.COLS); pc = c.shift(); ma = lambda n: c.rolling(n).mean(); hh = lambda n: h.shift().rolling(n).max(); ll = lambda n: l.shift().rolling(n).min()
    up = c > ma(200); known = ma(200).notna() & c.shift(252).notna(); ibs = ((c - l)/(h - l).replace(0, np.nan)).fillna(.5); sd = c.rolling(20).std(ddof=0); m20 = ma(20)
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean(); sig = macd.ewm(span=9, adjust=False).mean(); cross = lambda a, b: (a > b) & (a.shift() <= b.shift())
    mon = pd.Series(d.index.month, d.index); per = pd.Series(d.index.to_period('M'), d.index); day = per.groupby(per).cumcount() + 1; left = per.groupby(per).cumcount(ascending=False); never = pd.Series(False, d.index); month_end = left == 0
    if len(month_end): month_end.iloc[-1] = False                     # the last bar of the file is not a known month end
    S = {'Turtle 20-day breakout': (c > hh(20), c < ll(10), 2, 250, known), 'Turtle 55-day breakout': (c > hh(55), c < ll(20), 2, 250, known),
         'New 52-week high': (c > hh(252), c < ma(50), 2.5, 250, known), '12-month momentum, 1 month hold': (month_end & (c > c.shift(252)), never, 3, 21, known),
         'Cross above 200-day average': (cross(c, ma(200)), c < ma(200), 2.5, 250, known), 'Golden cross 50/200': (cross(ma(50), ma(200)), ma(50) < ma(200), 3, 250, known),
         'MACD cross above 200-day': (cross(macd, sig) & up, macd < sig, 2.5, 60, up), 'Bollinger breakout': (cross(c, m20 + 2*sd), c < m20, 2.5, 60, known),
         'Bollinger dip above 200-day': ((c < m20 - 2*sd) & up, c > m20, 2.5, 20, up), 'Connors RSI-2 above 200-day': ((rsi(c, 2) < 10) & up, c > ma(5), 2.5, 10, up),
         'Connors Double 7s': ((c <= c.rolling(7).min()) & up, c >= c.rolling(7).max(), 2.5, 20, up), 'IBS dip above 200-day': ((ibs < .2) & up, ibs > .8, 2.5, 10, up),
         '3 down days above 200-day': ((c < pc) & (pc < c.shift(2)) & (c.shift(2) < c.shift(3)) & up, c > ma(5), 2.5, 10, up),
         'Turn of the month': (left == 1, day == 3, 2.5, 6, known), 'Bullish engulfing above 200-day': ((pc < o.shift()) & (c > o) & (o <= pc) & (c >= o.shift()) & up, never, 2.5, 10, up),
         'Gap up 5%+ on 2x volume': ((o > 1.05*pc) & (c > o) & (v > 2*v.shift().rolling(50).mean()), never, 2.5, 20, known)}
    if rs is not None: S['Top 10% strength, 1 month hold'] = (month_end & (rs.reindex(d.index) >= .9), never, 3, 21, known)
    return {k: ((a & known).to_numpy(bool), b.to_numpy(bool), s, n, (p & known).to_numpy(bool)) for k, (a, b, s, n, p) in S.items()}

def trades(d, cls, rows, leave, k, maxb):
    """One position at a time. Stop first; gaps fill at the open; exit signal on the close fills at the next open."""
    o, h, l, c = (d[x].to_numpy() for x in data.COLS[:4]); pc = np.r_[np.nan, c[:-1]]; n = len(c); days = (d.index - d.index[0]).days.to_numpy()
    atr = pd.Series(np.nanmax([h - l, abs(h - pc), abs(l - pc)], axis=0)).rolling(20).mean().to_numpy(); K = COST[cls]; side, night = (K['spread']/2 + K['comm'])/100, K['swap']/100/365; out = []; free = 0
    for i in rows:
        j = i + 1
        if j >= n or i < free or not atr[i] > 0: continue
        e, r = o[j], k*atr[i]; s = e - r
        if s <= 0: continue
        z = min(n, j + maxb); hit = np.flatnonzero(l[j:z] <= s); x = np.flatnonzero(leave[j:z]); a = j + hit[0] if len(hit) else n + 9; b = j + x[0] + 1 if len(x) else j + maxb
        if a < b and a < n: q, px = a, (s if a == j else min(o[a], s))
        elif b < n: q, px = b, o[b]
        else: break                                                     # still open at the end of the data
        cost = (e + px)*side + (e + px)/2*night*(days[q] - days[j]); out.append((d.index[j], d.index[q], (px - e - cost)/r, cost/r)); free = q if a < b else q - 1
    return out

def measure(world, cls, rs, a, e, mid, seeds=5):
    pre = {s: setups(d, None if rs is None else rs[s]) for s, d in world.items()}; R = []
    for name in next(iter(pre.values())):
        go = lambda f: pd.DataFrame([x for s, d in world.items() for x in trades(d, cls, f(s, d, *pre[s][name]), *pre[s][name][1:4])], columns=['entry_date', 'exit_date', 'R', 'cost'])
        inside = lambda d, m: np.flatnonzero(m & (d.index >= a) & (d.index <= e)); t = go(lambda s, d, en, ex, k, n, p: inside(d, en))
        if len(t) < 40: R.append(dict(market=cls, strategy=name, trades=len(t))); continue
        def rnd(s, d, en, ex, k, n, p, g): q = inside(d, p); return np.sort(g.choice(q, min(len(q), int(en.sum())), replace=False))
        base = np.mean([go(lambda *x: rnd(*x, np.random.default_rng(i)) ).R.mean() for i in range(seeds)]); lo, hi = ci(t); h1, h2 = t[t.entry_date <= mid].R.mean(), t[t.entry_date > mid].R.mean(); m = t.R.mean(); m2 = (t.R - t.cost).mean()
        R.append(dict(market=cls, strategy=name, trades=len(t), win=100*(t.R > 0).mean(), avgR=m, lo90=lo, hi90=hi, half1=h1, half2=h2, avgR_2x=m2, random=base, days_held=(t.exit_date - t.entry_date).dt.days.mean(), avgR_without_top5=t.R.sort_values()[:-5].mean(),
                      stage1=bool(h1 > 0 and h2 > 0 and lo > 0 and m2 > 0 and m > base), stage2=bool(lo > 0 and m2 > 0)))
    return pd.DataFrame(R)

def job(a):
    part, cls = a
    if cls == 'stock':
        raw = data.stocks_long(); rs = rs_rank(pd.DataFrame({t: d.close for t, d in raw.items()})); f = set(data.ftmo_stocks(raw).values()); w = {t: d for t, d in raw.items() if (t in f) == (part == 'seen')}
        return part, measure(w, cls, rs, T(SPAN[cls][0]), END, T(SPAN[cls][1]), 5 if part == 'seen' else 1)
    if cls == 'crypto': w = data.crypto(False)
    else:
        w = data.stooq('1970-01-01'); w = {s: d for s, d in w.items() if (s in data.METALS) == (cls == 'metal')}
        if part == 'unseen': w = {s: d[:'2005-12-31'] for s, d in w.items()}; w = {s: d[(d.high > d.low).rolling(50).mean() > .9] for s, d in w.items()}; w = {s: d for s, d in w.items() if len(d) > 1000}      # old closes without real highs and lows are skipped
    if part == 'unseen': st = max(min(d.index[0] for d in w.values()), T('1970-01-01')); return part, measure(w, cls, None, st, T('2005-12-31'), st + (T('2005-12-31') - st)/2)
    return part, measure(w, cls, None, T(SPAN[cls][0]), END, T(SPAN[cls][1]))

if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(job, [('unseen', 'stock'), ('seen', 'stock'), ('seen', 'index'), ('seen', 'crypto'), ('seen', 'metal'), ('unseen', 'index'), ('unseen', 'metal')]))
    seen, new = (pd.concat([d for p, d in R if p == k], ignore_index=True).round(3) for k in ('seen', 'unseen')); seen.drop(columns='stage2').to_csv('reports/survey.csv', index=False); new.drop(columns='stage1').to_csv('reports/survey_unseen.csv', index=False)
    pd.set_option('display.width', 260); print(seen.drop(columns='stage2').to_string(index=False)); ok = seen[seen.stage1 == True]; print('\nSTAGE 1 PASSES ON UNSEEN DATA'); print(ok[['market', 'strategy', 'avgR']].merge(new, on=['market', 'strategy'], how='left', suffixes=('_seen', '')).drop(columns='stage1').to_string(index=False))
