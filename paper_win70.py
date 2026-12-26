"""Live paper test of the 70% win rate version with a runner. No orders and no messages: it fills book `win70` of the table paper_r2 in data/journal.db.
  python paper_win70.py         report and signals for the next US open (monitor.py updates it whenever a new stock file arrives)

RULE, fixed: one account, 5 places, shares FTMO lists among the 50 most traded, most traded first, one trade per share. Three entries, unchanged from their own tests:
  RSI2  2-day RSI under 10 in a strong uptrend, limit order 0.5 ATR(14) under the close, out at the open after a close above the 5-day average or 10 days. No runner.
  DIP   the first day of the week that the market's 2-day RSI is under 10. Out after 5 days if the first target was not reached.
  STOCH the strong-stock pullback of paper_pull.py. Out after 20 days, or once no longer in the strongest 15%, if the first target was not reached.
  Stop 2.5 ATR under the entry. DIP and STOCH sell 2/3 at +0.3R; the stop goes to the entry from the next day and the rest runs up to 60 trading days, DIP with a stop 3 ATR under the highest close.
FIRST SIGNAL DAY: Thursday 2026-12-24, so the first entries are at Monday's open, 2026-12-28. Written 2026-12-26, before that open.
TESTED (research/stress/win70_check.py): 2005-15 0.94 a week, 68.4% wins, +0.024R; 2016-Mar 2026 1.02 a week, 70.2%, +0.095R. The early sale makes most of the 70%: random strong shares with it win about 70% too. The mix was put together after seeing results.
WHAT COUNTS: trades logged before their entry open.
REVIEW at 60 closed on-time trades (about 14 months): go on only if 65% or more won AND the average is above 0. At 30 closed trades, stop if the average is under -0.2R.
60 trades cannot prove an edge this small, and a 70% strategy shows anything from 58% to 82% over 60 trades by luck alone."""
import numpy as np, pandas as pd
import paper_pull as pp, paper_r2 as r2
from falcon import journal
START, BOOK, REVIEW, EARLY = pd.Timestamp('2026-12-24'), 'win70', 60, 30; Q = pp.Q
CAP, K, TARGET, SOLD, RUN = 5, 2.5, .3, 2/3, 60
NAME = dict(RSI2='RSI-2 dip', DIP='market dip', STOCH='strong-stock pullback')
SET = dict(RSI2=dict(hold=10, per=8, atr='atr14', lim=.5, runner=False, trail=0.), DIP=dict(hold=5, per=6, atr='atr', lim=None, runner=True, trail=3.), STOCH=dict(hold=20, per=3, atr='atr', lim=None, runner=True, trail=0.))

def rules(W):
    """features and, per entry, the score where there is a signal and the table of early exits"""
    F, stoch, weak, _ = pp.rule(W); c = F['close']; days = c.index; mok = F['mok'].to_numpy(bool)[:, None]; low = F['mrsi'] < 10; wk = pd.Series((days + pd.Timedelta(days=1)).to_period('W-SUN'), days)
    rsi = F['elig'] & (c > F['ma50']) & (F['ma50'] > F['ma200']) & (F['rs'] >= .8) & (F['rsi2'] < 10); dip = F['elig'] & (low & ~wk.where(low).duplicated()).to_numpy()[:, None] & mok
    return F, dict(RSI2=(F['raw'].where(rsi), c > F['ma5']), DIP=(F['raw'].where(dip), None), STOCH=(stoch, weak))

def replay(W, start, only=None):
    """Closed, open and waiting trades for signals from `start` on. A place freed during a day is used again the next day."""
    F, J = rules(W); days, names = F['close'].index, F['close'].columns; O, H, L, C = (F[k].to_numpy(float) for k in ('open', 'high', 'low', 'close')); N = days.values.astype('datetime64[D]').astype(np.int64); z = len(N) - 1; d = lambda t: str(days[t].date())
    S = {n: s.to_numpy(float) for n, (s, _) in J.items()}; X = {n: None if x is None else x.to_numpy(bool) for n, (_, x) in J.items()}; A = {n: F[SET[n]['atr']].to_numpy(float) for n in J}; ok = np.ones(len(names), bool) if only is None else names.isin(list(only)); held, out = {}, []
    net = lambda h, px, t: (px - h['entry'] - Q['SIDE']*(px + h['entry']) - Q['NIGHT']*h['entry']*(N[t] - N[h['t']]))/h['dist']
    row = lambda h, j: dict(fam=h['fam'], sym=names[j], signal=d(h['t'] - 1), entry_at=d(h['t']), entry=float(h['entry']), stop=float(h['stop']), dist=float(h['dist']), why=h['sold'])
    def close(j, t, px): h = held[j]; h['gone'] = True; out.append(row(h, j) | dict(status='closed', exit_at=d(t), exit=float(px), R=float(h['got'] + h['left']*net(h, px, t)), due=None))
    def day(j, t, first):
        """one share through day t"""
        h = held[j]; m = SET[h['fam']]
        if C[t, j] != C[t, j]: return close(j, t, h['last']) if N[t] - N[h['seen']] > 10 else None
        if h['due']: return close(j, t, O[t, j])
        if L[t, j] <= h['stop']: return close(j, t, h['stop'] if first else min(O[t, j], h['stop']))
        goal = h['entry'] + TARGET*h['dist']
        if m['runner'] and h['left'] == 1 and H[t, j] >= goal: px = max(goal, O[t, j]); h['got'] = SOLD*net(h, px, t); h['left'] = 1 - SOLD; h['stop'] = h['entry']; h['sold'] = f'2/3 sold at {px:.2f} on {d(t)}'
        h.update(n=h['n'] + 1, seen=t, last=C[t, j], top=max(h['top'], C[t, j])); x = X[h['fam']]
        if h['left'] == 1: h['due'] = f"held {m['hold']} days" if h['n'] >= m['hold'] else ('closed above the 5-day average' if h['fam'] == 'RSI2' else 'no longer in the strongest 15%') if x is not None and x[t, j] else None
        else:
            if m['trail']: h['stop'] = max(h['stop'], h['top'] - m['trail']*h['atr'])
            h['due'] = f'held {RUN} days' if h['n'] >= RUN else None
    def order(t): return sorted(((-S[n][t, j], i, n, j) for i, n in enumerate(S) for j in np.flatnonzero(np.isfinite(S[n][t]) & ok)))
    a = max(1, days.searchsorted(start) + 1)
    for t in range(a, z + 1):
        for j in list(held): day(j, t, False)
        new = {}
        for _, _, n, j in order(t - 1):
            m = SET[n]; o, at = O[t, j], A[n][t-1, j]
            if len(held) >= CAP or j in held or new.get(n, 0) >= m['per'] or not o > 0 or not at > 0 or K*at >= .5*o: continue
            if m['lim']:
                x = C[t-1, j] - m['lim']*at
                if not L[t, j] <= x: continue
                o = min(o, x)
            new[n] = new.get(n, 0) + 1; r = max(K*at, .005*o); held[j] = dict(fam=n, entry=o, dist=r, stop=o - r, atr=at, t=t, n=0, seen=t, last=o, top=o, due=None, got=0., left=1., sold=None, gone=False); day(j, t, True)
        for j in [j for j, h in held.items() if h['gone']]: del held[j]
    out += [row(h, j) | dict(status='open', R=float(h['got'] + h['left']*net(h, h['last'], z)), due=h['due']) for j, h in held.items()]
    if days[z] >= start:
        free = CAP - len(held); new, taken = {}, set(held)          # a trade due out at the next open still fills its place that day
        for _, _, n, j in order(z):
            m = SET[n]; at = A[n][z, j]
            if not at > 0 or K*at >= .5*C[z, j]: continue
            px = C[z, j] - (m['lim'] or 0)*at; go = free > 0 and j not in taken and new.get(n, 0) < m['per']
            if go: free -= 1; taken.add(j); new[n] = new.get(n, 0) + 1
            r = max(K*at, .005*px); out.append(dict(fam=n, sym=names[j], signal=d(z), status='pending' if go else 'standby', ref=float(px), dist=float(r), stop=float(px - r), due=None, why=f"{NAME[n]}: {'limit order at' if m['lim'] else 'buy at the open, last close'} {px:.2f}" + (f', sell 2/3 at about {px + TARGET*r:.2f}' if m['runner'] else '')))
    return out

def update(con, now=None, W=None):
    now = now or pd.Timestamp.now('UTC').tz_localize(None); W = r2.panel() if W is None else W; r2.save(con, BOOK, replay(W, START, r2.listed()), now); return W

def report(con):
    r2.ready(con); T = pd.read_sql('select * from paper_r2 where book=? order by signal, sym', con, params=(BOOK,)); c = T[(T.late == 0) & (T.status == 'closed')]; n = len(c); L = [f'70% win rate with a runner. PAPER ONLY, unproven. Signals since {START.date()}.', f"Closed {n} of {REVIEW} for the review, open {(T.status == 'open').sum()}, waiting {(T.status == 'pending').sum()}, late {int(T.late.fillna(0).sum())}." + (f' {100*(c.R > 0).mean():.0f}% wins (tested 70%), {c.R.mean():+.2f}R average (tested +0.10R).' if n else '')]
    if n >= EARLY and c.R.mean() < -.2: L.append('STOP RULE MET: average under -0.2R.')
    if n >= REVIEW: L.append('REVIEW DUE: go on only if 65% or more won and the average is above 0.')
    x = T[T.status.isin(['pending', 'standby', 'open'])]; return '\n'.join(L + ['Now: ' + ('none' if x.empty else '\n' + x[['fam', 'sym', 'signal', 'status', 'ref', 'entry', 'stop', 'due', 'late', 'why']].round(2).to_string(index=False))])

if __name__ == '__main__': con = journal.connect(); W = update(con); print('bars to', W['close'].index[-1].date()); print(report(con))
