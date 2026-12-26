"""Paper trades for ONE fixed gold rule, started 2026-12-21 because the owner asked. No orders, no alerts, no real money: it only fills the table paper_gold in data/journal.db.
  python paper_gold.py          update from live prices, then print the report (monitor.py also updates it after each 4-hour bar)

RULE (do not change it: a new rule needs a new table and a new start date). Buys only, 4-hour chart, falcon/fx.py momentum():
  impulse   a new 20-bar high at least 4 ATR above the 10-bar low, within the last 15 bars
  pullback  38-62% of that impulse
  entry     next open after a bullish candle that closes above the previous bar's high
  stop      0.25 ATR under the pullback low, then trailed under each new confirmed swing low. At most 180 bars. One trade at a time.
REVIEW at 20 closed trades. Keep going only if the average is above 0 AND above the average of random gold buys over the same time. Below -0.5R at 20 trades: stop.
It did NOT pass the manual's test. This version was picked after seeing its 2017-2026 results, so only trades from START count as new evidence."""
import time
import numpy as np, pandas as pd, requests
from falcon import fx, journal
from falcon.data import RAW
from manual4 import costs
RULE, EXIT = ('directional candle', '4 ATR impulse', 'medium 38-62%'), 'swing trail'; START = pd.Timestamp('2026-12-21')      # chart clock: New York + 7 hours
FILE = RAW/'xau_perp_1h.parquet'; REVIEW = 20
TABLE = '''create table if not exists paper_gold(signal text primary key, logged_at text, late integer, status text, entry_at text, entry real, stop real, exit_at text, exit real, R real)'''

def utc(t): return (pd.Timestamp(t) - pd.Timedelta(hours=7)).tz_localize('America/New_York', ambiguous=False, nonexistent='shift_forward').tz_convert('UTC')

def prices():
    """Binance XAUUSDT hourly bars, completed only, saved and extended. The first run starts at the listing, 2025-12-11."""
    old = pd.read_parquet(FILE) if FILE.exists() else None; s = 0 if old is None else int(old.index[-1].timestamp()*1000) + 1; K = []
    while True:
        r = requests.get('https://fapi.binance.com/fapi/v1/klines', params=dict(symbol='XAUUSDT', interval='1h', limit=1500, startTime=s), timeout=30); r.raise_for_status(); k = r.json(); K += k
        if len(k) < 1500: break
        s = k[-1][0] + 1
    K = [x for x in K if x[6] < time.time()*1000]
    if K:
        n = pd.DataFrame([[float(v) for v in x[1:5]] for x in K], columns=['open', 'high', 'low', 'close'], index=pd.to_datetime([x[0] for x in K], unit='ms', utc=True)); old = n if old is None else pd.concat([old, n]); old = old[~old.index.duplicated()].sort_index()
        tmp = FILE.with_suffix('.tmp'); old.to_parquet(tmp); tmp.replace(FILE)
    return old

def frame(h):
    """Keeps the hours when spot gold trades, and only finished 4-hour bars."""
    ny = h.index.tz_convert('America/New_York'); t = (ny + pd.Timedelta(hours=7)).tz_localize(None); last = (t[-1] + pd.Timedelta(hours=1)).floor('4h'); return fx.Frame(h[(t.dayofweek < 5) & (ny.hour != 17) & (t < last)], '4H', False)

def replay(f, start, cost):
    """The same rules as fx.trades, but it also shows the trade that is still open."""
    q = fx.momentum(f)[RULE]; I = f.d.index; N = len(f.c); out = []; free = 0
    for t, s in zip(q['t'], q['stop']):
        if I[t] < start or t < 260 or t < free: continue
        x = dict(signal=str(I[t]), stop=float(s), status='pending')
        if t + 1 >= N: out.append(x); break
        j = t + 1; e = f.o[j]; r = e - s
        if not .5*f.A[t] <= r <= 8*f.A[t]: continue
        x |= dict(entry_at=str(I[j]), entry=float(e)); z = fx.leg(f, j, e, s, EXIT, np.nan, None, fx.MAXBARS['4H'], True)
        paid = lambda px, k: ((abs(e) + abs(px))*cost['side']/100 + abs(e)*cost['swap']/100*(f.days[min(k, N-1)] - f.days[j]))/r
        if z is None: out.append(x | dict(status='open', R=float((f.c[-1] - e)/r - paid(f.c[-1], N-1)))); break
        k, px, at_open = z; out.append(x | dict(status='closed', exit_at=str(I[min(k, N-1)]), exit=float(px), R=float((px - e)/r - paid(px, k)))); free = k - 1 if at_open else k
    return out

def save(con, rows, now):
    """Closed rows are never changed again. late = first logged over 4 hours after the signal, for example after the PC was off."""
    con.execute(TABLE)
    for x in rows:
        con.execute('insert or ignore into paper_gold(signal,logged_at,late,status) values(?,?,?,?)', (x['signal'], str(now)[:19], int(now - utc(x['signal']) > pd.Timedelta(hours=4)), 'pending'))
        con.execute(f"update paper_gold set {','.join(k + '=?' for k in x)} where signal=? and status!='closed'", (*x.values(), x['signal']))
    live = [x['signal'] for x in rows]; con.execute(f"update paper_gold set status='rejected' where status='pending' and signal not in ({','.join('?'*len(live))})", live); con.commit()          # the next open made the stop too close or too far

def gold_cost(f): return costs('XAUUSD', False, float(f.c[-1]))
def update(con, now=None):
    f = frame(prices()); save(con, replay(f, START, gold_cost(f)), now or pd.Timestamp.now('UTC')); return f

def random_buys(f, n, dist, sets=200):
    """Average R of random buys since START with the same count, stop sizes and exit."""
    pool = np.flatnonzero((f.d.index >= START) & (np.arange(len(f.c)) >= 260))[:-1]; m = []
    for s in range(sets):
        r = np.random.default_rng(s); b = np.sort(r.choice(pool, min(n, len(pool)), replace=False)); x = [v[2] for v in fx.trades(f, dict(t=b, kind='open', price=None, life=1, tgt=None, dyn=None, stop=f.c[b] - r.choice(dist, len(b))*f.A[b]), EXIT, gold_cost(f))]; m += [np.mean(x)] if x else []
    return np.array(m)

def report(con, f=None):
    con.execute(TABLE); t = pd.read_sql('select * from paper_gold order by signal', con); c = t[t.status == 'closed']; n = len(c); L = [f"PAPER ONLY, unproven: gold momentum pullback, buys, since {START:%Y-%m-%d}. Closed {n} of {REVIEW} needed for a review; open {(t.status == 'open').sum()}, pending {(t.status == 'pending').sum()}, logged late {int(t.late.fillna(0).sum())}."]
    if n: L.append(f'{100*(c.R > 0).mean():.0f}% wins, average {c.R.mean():+.2f}R, total {c.R.sum():+.1f}R after costs.')
    if n >= 5 and f is not None:
        A = pd.Series(f.A, f.d.index.astype(str)).shift(); m = random_buys(f, n, ((c.entry - c.stop)/c.entry_at.map(A)).dropna().to_numpy()); L.append(f'Random gold buys over the same time: {m.mean():+.2f}R; the rule beats {100*(c.R.mean() > m).mean():.0f}% of random sets.')
    if n >= REVIEW: L.append('REVIEW DUE. Rule set in advance: continue only if the average is above 0 and above random buys; stop if it is under -0.5R.')
    return '\n'.join(L) + ('\n' + t.tail(10).round(2).to_string(index=False) if len(t) else '')

if __name__ == '__main__':
    con = journal.connect(); print(report(con, update(con)))
