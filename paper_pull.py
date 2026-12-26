"""Live paper test of the strong-stock pullback (STOCH in quantconnect/qc_new_rules.py). No orders and no messages: it fills books `pull` and `pull_all` of the table paper_r2 in data/journal.db.
  python paper_pull.py          report and signals for the next US open (monitor.py updates it whenever a new stock file arrives)

RULE, fixed: among the 50 most traded US stocks, one of the strongest 15%, above its 200-day average, closing in the lowest 30% of its last 5 days' range, while the market line is above its 200-day average. Buy at the next open, strongest first, 3 new a day, 8 open. Stop 2.5 x ATR(20), working from the entry day. Out at the next open once it is no longer in the strongest 15%, or after 20 trading days.
FIRST SIGNAL DAY: Thursday 2026-12-24, so the first entries are at Monday's open, 2026-12-28. Written 2026-12-25, before that open.
BOOKS: `pull` = shares FTMO lists (the one that counts). `pull_all` = all 50, as in the backtest, for comparison.
WHAT COUNTS: trades logged before their entry open. TESTED: QuantConnect 1999-Mar 2026 with failed companies +0.096R, 46% wins, 2,274 trades; own data +0.119R. About half of that came from owning strong shares.
REVIEW at 60 closed on-time trades in `pull`: go on only if the average is above 0 AND above random strong shares on the same days. At 30 closed trades, stop if the average is under -0.3R.
60 trades cannot prove an edge this small. They can show that live results are clearly worse than the test."""
import sys, types, pathlib
import numpy as np, pandas as pd
import paper_r2 as r2
from falcon import journal
START, FAM, REVIEW, EARLY = pd.Timestamp('2026-12-24'), 'P1', 60, 30; K, HOLD, PER, SLOTS = 2.5, 20, 3, 8
Q = {}; _m = types.ModuleType('AlgorithmImports'); _m.QCAlgorithm = object; sys.modules.setdefault('AlgorithmImports', _m)
exec((pathlib.Path(__file__).parent/'quantconnect/qc_new_rules.py').read_text(encoding='utf-8'), Q)

def rule(W):
    """features, score where there is a signal, leave table, standing conditions (for the random comparison)."""
    F = Q['features']({k: W[k] for k in (*r2.OHLCV, 'elig', 'mkt')}); c = F['close']; lo, hi = F['low'].rolling(5).min(), F['high'].rolling(5).max()
    base = F['elig'] & (c > F['ma200']) & (F['rs'] >= .85) & F['mok'].to_numpy(bool)[:, None]; return F, F['raw'].where(base & (c - lo <= .3*(hi - lo))), ~(F['rs'] >= .85), base

def replay(W, start, only=None):
    """Closed, open and pending trades for signals from `start` on. Same order of events as qc_new_rules.simulate; the last day's trades stay open."""
    F, s, leave, _ = rule(W); c = F['close']; days, names = c.index, c.columns; O, L, C, A, X = (x.to_numpy(float) for x in (F['open'], F['low'], c, F['atr'], leave)); N = days.values.astype('datetime64[D]').astype(np.int64); d = lambda t: str(days[t].date())
    S = s.to_numpy(float).copy(); S[:days.searchsorted(start)] = np.nan
    if only is not None: S[:, ~names.isin(list(only))] = np.nan
    score = Q['order'](S); held, out = {}, []; z = len(N) - 1; cost = lambda h, px, t: (px - h['entry'] - Q['SIDE']*(px + h['entry']) - Q['NIGHT']*h['entry']*(N[t] - N[h['t']]))/h['dist']
    def close(j, t, px): h = held.pop(j); out.append(row(h, j) | dict(status='closed', exit_at=d(t), exit=float(px), R=float(cost(h, px, t)), due=None))
    row = lambda h, j: dict(fam=FAM, sym=names[j], signal=d(h['t'] - 1), entry_at=d(h['t']), entry=float(h['entry']), stop=float(h['stop']), dist=float(h['dist']))
    for t in range(max(1, days.searchsorted(start)), z + 1):
        late, gone = 0, set()
        for j in list(held):
            h = held[j]
            if C[t, j] != C[t, j]:
                if N[t] - N[h['seen']] > 10: close(j, t, h['last'])
            elif h['due']: close(j, t, O[t, j])
            elif L[t, j] <= h['stop']:
                if O[t, j] > h['stop']: late += 1; gone.add(j)
                close(j, t, min(O[t, j], h['stop']))
            else: h['n'] += 1; h.update(seen=t, last=C[t, j], due=f'held {HOLD} days' if h['n'] >= HOLD else 'no longer in the strongest 15%' if X[t, j] else None)
        new = 0
        for j in score.get(t - 1, ()):
            if new >= PER or len(held) + late >= SLOTS: break
            o, a = O[t, j], A[t-1, j]
            if j in held or j in gone or not o > 0 or not a > 0 or K*a >= .5*o: continue
            new += 1; r = max(K*a, .005*o); held[j] = dict(entry=o, dist=r, stop=o - r, t=t, n=1, seen=t, last=C[t, j], due='no longer in the strongest 15%' if X[t, j] else None)
            if L[t, j] <= o - r: close(j, t, o - r); late += 1
    out += [row(h, j) | dict(status='open', R=float(cost(h, h['last'], z)), due=h['due']) for j, h in held.items()]
    free = SLOTS - sum(not h['due'] for h in held.values()); n = 0
    for j in score.get(z, ()):
        if n >= PER: break
        if not A[z, j] > 0 or K*A[z, j] >= .5*C[z, j]: continue
        busy = j in held and not held[j]['due']; go = not busy and free > 0; n += not busy; free -= go; r = max(K*A[z, j], .005*C[z, j]); lo, hi = np.nanmin(L[z-4:z+1, j]), np.nanmax(F['high'].iloc[z-4:z+1, j])
        out.append(dict(fam=FAM, sym=names[j], signal=d(z), status='pending' if go else 'standby', ref=float(C[z, j]), dist=float(r), stop=float(C[z, j] - r), due=None, why=f"Strength: top {max(1, round(100*(1 - float(F['rs'].iat[z, j]))))}% of the 50 most traded (rule: top 15%)\nPullback: closed {100*(C[z, j] - lo)/(hi - lo):.0f}% up its 5-day range (rule: 30% or lower)\n{100*(C[z, j]/float(F['ma200'].iat[z, j]) - 1):+.0f}% from its 200-day average"))
    return out

def update(con, now=None, W=None):
    now = now or pd.Timestamp.now('UTC').tz_localize(None); W = r2.panel() if W is None else W
    for book, only in (('pull', r2.listed()), ('pull_all', None)): r2.save(con, book, replay(W, START, only), now)
    return W

def randoms(W, only, sets=200):
    """Average R of random strong shares on the same signal days, same exits."""
    F, s, leave, base = rule(W); ok = base.columns.isin(list(only)); a = W['close'].index.searchsorted(START); S = (s.notna().to_numpy() & ok); S[:a] = False; pool = base.to_numpy(bool) & ok; P = [F[k].to_numpy(float) for k in ('open', 'low', 'close')] + [F['close'].index.values.astype('datetime64[D]').astype(np.int64)]; out = []
    for i in range(sets):
        g = np.random.default_rng(i); t = Q['simulate'](P, F['atr'].to_numpy(float), {int(d): [int(j) for j in g.permutation(np.flatnonzero(pool[d]))[:S[d].sum()]] for d in np.flatnonzero(S.any(1))}, leave.to_numpy(bool), K, HOLD, PER, SLOTS); out += [np.mean([x[2] for x in t])] if t else []
    return np.array(out)

def report(con, W=None):
    r2.ready(con); T = pd.read_sql("select * from paper_r2 where book in ('pull','pull_all') order by signal, sym", con); L = [f'Strong-stock pullback. PAPER ONLY, unproven. Signals since {START.date()}.']
    for book in ('pull', 'pull_all'):
        t = T[T.book == book]; ok = t[t.late == 0]; c = ok[ok.status == 'closed']; n = len(c); L.append(f"{'FTMO shares' if book == 'pull' else 'All 50 (comparison)'}: closed {n}{f' of {REVIEW} for the review' if book == 'pull' else ''}, open {(t.status == 'open').sum()}, waiting {(t.status == 'pending').sum()}, late {int(t.late.fillna(0).sum())}." + (f' {100*(c.R > 0).mean():.0f}% wins, {c.R.mean():+.2f}R average.' if n else ''))
        if book == 'pull' and n >= 20 and W is not None: m = randoms(W, r2.listed()); L.append(f'Random strong shares on the same days: {m.mean():+.2f}R; the rule beats {100*(c.R.mean() > m).mean():.0f}%.')
        if book == 'pull' and n >= EARLY and c.R.mean() < -.3: L.append('STOP RULE MET: average under -0.3R.')
        if book == 'pull' and n >= REVIEW: L.append('REVIEW DUE: go on only if above 0 and above random strong shares.')
    x = T[T.status.isin(['pending', 'standby', 'open'])]; return '\n'.join(L + ['Now: ' + ('none' if x.empty else '\n' + x[['book', 'sym', 'signal', 'status', 'ref', 'entry', 'stop', 'due', 'late']].round(2).to_string(index=False))])

if __name__ == '__main__': con = journal.connect(); W = update(con); print('bars to', W['close'].index[-1].date()); print(report(con, W))
