"""Lead researcher's independent checks. Uses none of the desks' code.
  stock   rebuild the Connors rule from its written text and compare with research/connors/trades.csv
  live    today's live setups on the same held-back years
  odds    FTMO 2-Step odds for a desk's trades at six risk levels: python research/recheck.py odds connors"""
import pathlib, pickle, sys
sys.path.insert(0, '.')
import numpy as np, pandas as pd
from falcon import data
from stocks17y import ci
T = pd.Timestamp; HOLD = T('2019-01-01')

def line(t): lo, hi = ci(t); w = (t.entry_date.max() - t.entry_date.min()).days/7; return f'{len(t)} trades, {len(t)/w:.2f} a week, {100*(t.R > 0).mean():.1f}% wins, {t.R.mean():+.3f}R, range {lo:+.3f} to {hi:+.3f}' + (f', 2x costs {(t.R - t.cost).mean():+.3f}R' if 'cost' in t else '')

def stock():
    L = data.stocks_long(); C = pd.DataFrame({s: d.close for s, d in L.items()}); m = (1 + C.pct_change(fill_method=None).mean(axis=1).fillna(0)).cumprod(); ch = m.diff(); up, dn = ch.clip(lower=0), -ch.clip(upper=0)
    r = 100 - 100/(1 + up.ewm(alpha=.5, adjust=False).mean()/dn.ewm(alpha=.5, adjust=False).mean()); cal = C.index; sw = pd.read_csv('knowledge/ftmo_all.csv').set_index('code'); names = data.ftmo_stocks(L); score = {}; B = {}
    for f, t in names.items(): d = L[t].reindex(cal); c = d.close; g = lambda n: c/c.shift(n) - 1; pc = c.shift(); tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1); score[t] = .4*g(63) + .2*(g(126) + g(189) + g(252)); B[t] = d.assign(atr=tr.rolling(20).mean(), sw=abs(min(0, sw.swapLong.get(f, np.nan)))/100/c.dropna().iloc[-1])
    S = pd.DataFrame(score); med = np.median([b.sw.iloc[-1] for b in B.values() if b.sw.iloc[-1] > 0]); out = []; used = set(); held = {}
    for i in range(252, len(cal) - 1):
        day = cal[i+1]; wk = day.isocalendar()[:2]
        if day < HOLD or wk in used or not r.iloc[i] < 20: continue
        n = 0
        for s in S.iloc[i].dropna().sort_values(ascending=False).index:
            if n == 6: break
            b = B[s]
            if held.get(s, -1) > i + 1 or not b.atr.iloc[i] > 0 or np.isnan(b.open.iloc[i+1]): continue
            e = b.open.iloc[i+1]; w = 2.5*b.atr.iloc[i]; st = e - w
            for x in range(i + 1, len(cal)):
                q = b.iloc[x]
                if x == i + 6: px = q.open; break
                if q.low <= st: px = st if x == i + 1 else min(q.open, st); break
            else: px = q.close
            k = (e + px)*.054/100 + e*(q.sw or med)*(cal[x] - day).days; out.append((s, day, cal[x], e, st, px, (px - e - k)/w, k/w)); held[s] = x; n += 1
        if n: used.add(wk)
    t = pd.DataFrame(out, columns=['sym', 'entry_date', 'exit_date', 'entry', 'stop', 'exit', 'R', 'cost']); d = pd.read_csv('research/connors/trades.csv', parse_dates=['entry_date', 'exit_date']); j = t.merge(d, on=['sym', 'entry_date'], how='outer', suffixes=('', '_d')); print('mine  :', line(t)); print('desk  :', line(d)); print('same trades', int((j.R.notna() & j.R_d.notna()).sum()), 'only mine', int(j.R_d.isna().sum()), 'only desk', int(j.R.isna().sum()), '| biggest R gap', round((j.R - j.R_d).abs().max(), 3))
    for a, b in (('2019', '2022'), ('2023', '2026')): print(a, b, line(t[(t.entry_date >= a) & (t.entry_date < str(int(b) + 1))]))

def live():
    from falcon.build import LIVE
    from falcon.engine import run, signals
    B, ok = pickle.load(open('data/cache/risk_books.pkl', 'rb'))
    for cls, st in LIVE.items():
        b = {k: v for k, v in B.items() if v.cls == cls}; sig = {d: [x for x in v if cls != 'crypto' or d in ok[x[1]]] for d, v in signals(b, {cls: st}).items()}
        for a, e in (('2011-01-03' if cls != 'crypto' else '2018-01-01', '2026-12-18'), ('2019-01-01' if cls != 'crypto' else '2022-07-01', '2026-12-18')): _, t = run(b, sig, T(a), T(e), risk=1e-5, max_open=9999); print(cls, st[0], a, '->', line(t))

def odds(desk, px):
    """Every open trade is marked at its worst price of the day at the same moment. Risk is % of the starting balance."""
    t = pd.read_csv(f'research/{desk}/trades.csv', parse_dates=['entry_date', 'exit_date']); cal = sorted(set().union(*[px[s].index for s in t.sym.unique()])); cal = pd.DatetimeIndex(cal); cal = cal[cal >= t.entry_date.min()]; pos = {d: i for i, d in enumerate(cal)}; W = []
    for x in t.itertuples():
        d = px[x.sym].loc[x.entry_date:x.exit_date]; g = 1 if x.side == 'long' else -1; w = abs(x.entry - x.stop); worst = (d.low if g > 0 else d.high); lo = np.maximum((worst - x.entry)*g/w, (x.stop - x.entry)*g/w) - x.cost; cl = (d.close - x.entry)*g/w - x.cost; cl.iloc[-1] = lo.iloc[-1] = x.R; W.append((pos[d.index[0]], [pos[i] for i in d.index], lo.to_numpy(), cl.to_numpy()))
    W.sort(key=lambda z: z[0]); n = len(cal)
    def phase(i, risk, goal, stop):
        L, C = np.zeros(n + 1), np.zeros(n + 1)
        for s, ix, lo, cl in W:
            if s >= i: L[ix] += lo; C[ix] += cl; L[ix[-1]+1:] += cl[-1]; C[ix[-1]+1:] += cl[-1]
        L, C = L[:n]*risk, C[:n]*risk; prev = 0.
        for k in range(i, min(stop, n)):
            if L[k] <= -.10 or C[k] <= -.10: return 'total', k
            if min(L[k], C[k]) <= prev - .05: return 'daily', k
            if C[k] >= goal: return 'pass', k
            prev = C[k]
        return 'open', k
    R = []
    for risk in (.0025, .005, .0075, .01, .015, .02):
        o = []
        for i in range(0, n - 252, 10):
            a, k = phase(i, risk, .10, i + 252)
            if a == 'pass': a, k = phase(k + 1, risk, .05, i + 252) if k + 1 < min(i + 252, n) else ('open', k)
            o.append((a, k - i))
        a = [x[0] for x in o]; R.append(dict(risk=f'{risk:.2%}', starts=len(o), passed=round(100*np.mean([x == 'pass' for x in a])), failed=round(100*np.mean([x in ('total', 'daily') for x in a])), still_open=round(100*np.mean([x == 'open' for x in a])), pass_120d=round(100*np.mean([x == 'pass' and k <= 84 for x, k in o]))))
    R = pd.DataFrame(R); R.to_csv(f'reports/odds_{desk}.csv', index=False); print(R.to_string(index=False))

if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'stock': stock()
    if a == 'live': live()
    if a == 'odds': odds('connors', data.stocks_long())
