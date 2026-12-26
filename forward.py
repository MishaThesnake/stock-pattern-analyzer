"""Forward test scoreboard: live paper results against the backtest, and the owner's real fills against the theoretical ones. Reads data/journal.db, changes nothing, places nothing.
  python forward.py
A strategy is reviewed after at least 12 weeks AND 30 closed on-time trades (the review of 2026-12-21 found a clear yes or no needs hundreds, so this only catches bad fills and broken rules)."""
import pandas as pd
from falcon import journal
START = pd.Timestamp('2026-12-18'); WEEKS, TRADES = 12, 30
TESTED = dict(A1=('RSI-2 dip', .081, .02, .14, 67), T1=('Market dip', .089, .03, .15, 57), T4=('Smooth leaders', .128, .05, .21, 51), T2=('Breakout', .172, .06, .29, 35), T3=('Gap up', .315, .07, .56, 43), T5=('Growth after earnings', .174, .05, .30, 49), P1=('Strong-stock pullback', .119, .05, .19, 48), W1=('70% wins + runner', 0.057, 0.019, 0.098, 70), T6=('Gold pullback', .248, 0., .51, 38), A2=('Minervini, metals', .488, .04, .96, 33))          # reports/validation/summary.csv: name, average R, 90% range, win %
STATUS = dict(A1='paper test', T1='paper test', T4='paper test', P1='paper test', W1='paper test')          # the rest: watch only, or on paper because the owner asked
FAM = dict(F1='T1', F3='T2', F4='T3', F8='T4', G2='T5', P1='P1', RSI2='W1', DIP='W1', STOCH='W1')
def has(con, t): return bool(con.execute('select 1 from sqlite_master where name=?', (t,)).fetchone())
def rows(con):
    """One line per signal: id, status (pending, open, closed, not filled, other), R, late."""
    q = lambda s: pd.read_sql(s, con); out = []
    if has(con, 'signals'): t = q("select sym, signal_date signal, cls, strat, status, entry, R, logged_at from signals where (cls='stock' and strat='rsi2dip') or (cls='metal' and strat='trend')"); out.append(t.assign(id=t.cls.map({'stock': 'A1', 'metal': 'A2'}), late=0))
    if has(con, 'paper_r2'): t = q("select sym, signal, fam, status, entry, R, late, logged_at from paper_r2 where book in ('ftmo','g2','pull','win70')"); out.append(t.assign(id=t.fam.map(FAM)))
    if has(con, 'paper_gold'): out.append(q("select 'XAUUSD' sym, signal, status, entry, R, late, logged_at from paper_gold").assign(id='T6'))
    c = ['id', 'sym', 'signal', 'status', 'entry', 'R', 'late', 'logged_at']; return pd.concat([x[c] for x in out if len(x)], ignore_index=True) if any(len(x) for x in out) else pd.DataFrame(columns=c)
def board(con):
    T = rows(con); out = []
    for k, (n, r, lo, hi, w) in TESTED.items():
        t = T[T.id == k]; ok = t[t.late.fillna(0).astype(int) == 0]; c = ok[ok.status == 'closed']; m = len(c)
        out.append(dict(id=k, name=n, status=STATUS.get(k, 'watch only'), signals=len(t), waiting=int((t.status == 'pending').sum()), open=int((t.status == 'open').sum()), closed=m, not_filled=int(t.status.isin(['not filled', 'unfilled', 'standby']).sum()), late=len(t) - len(ok), withdrawn=int((t.status == 'revised').sum()), live_R=c.R.astype(float).mean() if m else None, live_win=100*(c.R.astype(float) > 0).mean() if m else None, tested_R=r, tested_win=w, inside=None if m < TRADES else bool(lo <= c.R.astype(float).mean() <= hi)))
    return pd.DataFrame(out)
def fills(con):
    """The owner's real entries against the tracker's entries, in R (above 0 = the owner paid more), and signals of the last weeks not taken."""
    if not has(con, 'my_trades') or not has(con, 'paper_r2'): return pd.DataFrame(), 0
    t = pd.read_sql("select m.sym, m.fam, m.signal, m.entry mine, p.entry paper, m.entry - m.stop0 dist from my_trades m join paper_r2 p on p.sym=m.sym and p.fam=m.fam and p.signal=m.signal and p.book in ('ftmo','g2') where m.status!='skipped' and p.entry is not null and m.entry is not null", con); t['worse_R'] = (t.mine - t.paper)/t.dist
    n = con.execute("select count(*) from paper_r2 p where book in ('ftmo','g2') and status in ('open','closed') and not exists (select 1 from my_trades m where m.sym=p.sym and m.fam=p.fam and m.signal=p.signal and m.status!='skipped')").fetchone()[0]; return t, n
def report(con, now=None):
    now = now or pd.Timestamp.now(); b = board(con); f, missed = fills(con); w = max((now - START).days, 0)/7; s = lambda v: '-' if v is None or v != v else f'{v:+.2f}R'; L = [f'Forward test, week {w:.0f} of at least {WEEKS}. Paper results, not real money.', '', '| Strategy | Status | Signals | Waiting | Open | Closed | Not filled | Late | Live avg | Tested avg |', '|---|---|---|---|---|---|---|---|---|---|']
    L += [f'| {r.id} {r["name"]} | {r.status} | {r.signals} | {r.waiting} | {r.open} | {r.closed} | {r.not_filled} | {r.late} | {s(r.live_R)} | {s(r.tested_R)} |' for _, r in b.iterrows()]
    L += ['', f'Your real fills compared: {len(f)}' + (f', on average {f.worse_R.mean():+.2f}R worse than the tracker.' if len(f) else '.'), f'Tracked trades you did not take or did not report: {missed}.']
    due = [r['name'] for _, r in b.iterrows() if r.closed >= TRADES and w >= WEEKS]; L.append('Review due: ' + (', '.join(due) if due else 'none yet.')); return '\n'.join(L)
if __name__ == '__main__': print(report(journal.connect()))
