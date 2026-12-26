"""REJECTED 2026-12-25, never started. Would have been the paper test of shorting crypto 10%+ under its 25-day average (opposite of the Kotegawa dip).
Traded as it could be live, on our own feed 2018-2026: 2,215 trades, -0.005R, 46% wins, 90% range -0.08 to +0.07R. The +0.12R of opposite.py came from same-day re-entries at an open that had passed (same_day.py).
replay() is kept as the evidence."""
import numpy as np, pandas as pd
from falcon import data, journal
DROP, LINE, K, HOLD = .10, 25, 2.5, 20; SIDE, NIGHT = .115, .0822; START = pd.Timestamp('2026-12-25'); WEEKS, REVIEW = 12, 60
TABLE = '''create table if not exists paper_short(sym text, signal text, logged_at text, late integer, status text, entry_at text, entry real, risk real, exit_at text, exit real, R real, primary key(sym, signal))'''

def replay(d, start=START):
    """All trades of one coin. The newest signal is 'pending' until the next day's bar is complete."""
    O, L, C = (d[k].to_numpy(float) for k in ('open', 'low', 'close')); p = d.close.shift(); a = pd.concat([d.high - d.low, (d.high - p).abs(), (d.low - p).abs()], axis=1).max(axis=1).rolling(14).mean().to_numpy(); m = d.close.rolling(LINE).mean().to_numpy(); I = d.index; n = len(C); out = []; free = 0
    for t in np.flatnonzero((C < (1 - DROP)*m) & np.isfinite(a) & (I >= start)):
        j = t + 1; r = K*a[t]
        if j < free: continue
        if j >= n: out.append(dict(sym=None, signal=str(I[t].date()), status='pending', risk=r)); break
        e = O[j]
        if not 0 < r < .9*e: continue
        k = j; leave = False; q = None
        while k < n:
            if leave: q = O[k]; break
            if L[k] <= e - r: q = e - r if k == j else min(O[k], e - r); break
            leave = C[k] > m[k] or k - j + 1 >= HOLD; k += 1
        x = C[-1] if q is None else q; z = min(k, n - 1); R = (e - x)/r - SIDE/100*(e + x)/r - NIGHT/100*e*(I[z] - I[j]).days/r
        out.append(dict(sym=None, signal=str(I[t].date()), status='open' if q is None else 'closed', entry_at=str(I[j].date()), entry=e, risk=r, R=R, **({} if q is None else dict(exit_at=str(I[z].date()), exit=q)))); free = n + (not leave) if q is None else k + (not leave)          # a new trade can start at the open where the old one is covered, not on a day it was covered later
    return out

def save(con, sym, rows, now):
    """Closed rows never change. late = first logged over a day after the signal's close, for example after the PC was off."""
    con.execute(TABLE)
    for x in rows:
        x = x | dict(sym=sym); con.execute('insert or ignore into paper_short(sym,signal,logged_at,late,status) values(?,?,?,?,?)', (sym, x['signal'], str(now)[:19], int(now - pd.Timestamp(x['signal']) > pd.Timedelta(days=2)), 'pending'))
        con.execute(f"update paper_short set {','.join(k + '=?' for k in x)} where sym=? and signal=? and status!='closed'", (*x.values(), sym, x['signal']))
    con.commit()

def update(con, D=None, now=None):
    """Returns the number of coins with yesterday's bar."""
    now = now or pd.Timestamp.now('UTC').tz_localize(None); D = data.crypto(False) if D is None else D; n = 0
    for s, d in D.items():
        if (now.normalize() - d.index[-1]).days > 2: continue          # stale prices: leave the coin alone
        save(con, s, replay(d), now); n += 1
    return n

def random_shorts(t, D, sets=300):
    """Average R of random shorts since START: the same coins, risk and holding days as the closed trades."""
    rng = np.random.default_rng(0); M = []
    for x in t.itertuples():
        d = D[x.sym]; i = np.flatnonzero(d.index > START); h = max((pd.Timestamp(x.exit_at) - pd.Timestamp(x.entry_at)).days, 1); i = i[i + h < len(d)]
        if len(i): k = rng.choice(i, sets); e, z = d.open.to_numpy(float)[k], d.open.to_numpy(float)[k + h]; r = x.risk/x.entry; M.append((1 - z/e)/r - SIDE/100*(1 + z/e)/r - NIGHT/100*h/r)
    return np.mean(M, axis=0) if M else np.array([])

def report(con, D=None):
    con.execute(TABLE); t = pd.read_sql('select * from paper_short order by signal, sym', con); c = t[(t.status == 'closed') & (t.late == 0)]; n = len(c); w = max((pd.Timestamp.now() - START).days, 0)/7
    L = [f"PAPER ONLY, unproven: shorting weak crypto since {START:%Y-%m-%d}. Week {w:.0f} of {WEEKS}. Closed {n} of {REVIEW} needed; open {(t.status == 'open').sum()}, pending {(t.status == 'pending').sum()}, logged late {int(t.late.fillna(0).sum())}."]
    if n:
        L.append(f'{100*(c.R > 0).mean():.0f}% wins, average {c.R.mean():+.2f}R after costs (backtest +0.12R), worst {c.R.min():+.1f}R, on {c.entry_at.nunique()} different entry days.')
        m = random_shorts(c, D if D is not None else data.crypto(False))
        if len(m): L.append(f'Random shorts of the same coins: {m.mean():+.2f}R on average; {100*(m >= c.R.mean()).mean():.0f}% of random sets did as well.')
    return '\n'.join(L)
if __name__ == '__main__': print(report(journal.connect()))
