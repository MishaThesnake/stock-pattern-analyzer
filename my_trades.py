"""The owner's REAL trades, entered by hand from what they say in chat. It only records and reminds: it never places, changes or closes an order and has no access to FTMO or MT5.
  python my_trades.py add AMD 515 406 5 [F3]     bought at 515, stop 406, 5 shares (strategy F1, F3, F4, F8 or G2; taken from the newest signal if left out)
  python my_trades.py sold AMD 733 1.67          sold part; without a share count, everything left
  python my_trades.py stop AMD 515               the stop now sits at 515
  python my_trades.py skip CSCO                  signal not taken, so its tracker messages stop
  python my_trades.py                            list
PLAN (the owner, 2026-12-20): three targets, a third sold at each, stop to the entry after TP1. TP1 at +2R was the owner's choice; +4R and +6R are the tested defaults (research/round2/tp3.py).
PRICES: Binance's live copy of the US share every 15 minutes in the US session, where one exists and its price fits the entry (TUSDT is a coin, not AT&T); otherwise daily bars, hours later. Never FTMO's own quote."""
import sys
import pandas as pd, requests
from falcon import data, journal
PLAN = (2, 4, 6); HOLD = {'F1': 5, 'F4': 60, 'F8': 20, 'G2': 20}; NAME = {'F1': 'market dip', 'F3': 'breakout', 'F4': 'gap up', 'F8': 'smooth leaders', 'G2': 'growth after earnings'}
TABLE = '''create table if not exists my_trades(id integer primary key, sym text, fam text, signal text, opened text, entry real, stop0 real, stop real, shares real, left real, banked real default 0, tp1 real, tp2 real, tp3 real, hit1 text, hit2 text, hit3 text, status text, closed text)'''
money = lambda v: f'${v:,.2f}'
def utcnow(): return pd.Timestamp.now('UTC').tz_localize(None)
def signal(con, sym, fam=None):
    if not con.execute("select 1 from sqlite_master where name='paper_r2'").fetchone(): return None
    return con.execute("select fam, signal from paper_r2 where book in ('ftmo','g2') and sym=? and (? is null or fam=?) and status!='standby' order by signal desc, fam limit 1", (sym, fam, fam)).fetchone()
def live(con, sym):
    r = con.execute("select * from my_trades where sym=? and status='open' order by id", (sym,)).fetchall()
    if len(r) != 1: raise SystemExit(f'{len(r)} open trades in {sym}')
    return r[0]
def add(con, sym, entry, stop, shares, fam=None, now=None):
    con.execute(TABLE); entry, stop, shares = float(entry), float(stop), float(shares); r = entry - stop
    if r <= 0 or shares <= 0: raise SystemExit('the stop must be below the entry, and shares above zero')
    s = signal(con, sym, fam); fam = fam or (s and s['fam']); con.execute('insert into my_trades(sym,fam,signal,opened,entry,stop0,stop,shares,left,tp1,tp2,tp3,status) values(?,?,?,?,?,?,?,?,?,?,?,?,?)', (sym, fam, s and s['signal'], str(now or utcnow())[:19], entry, stop, stop, shares, shares, *(entry + k*r for k in PLAN), 'open')); con.commit()
def skip(con, sym):
    con.execute(TABLE); s = signal(con, sym)
    if not s: raise SystemExit(f'no signal for {sym}')
    con.execute("insert into my_trades(sym,fam,signal,opened,status) values(?,?,?,?,'skipped')", (sym, s['fam'], s['signal'], str(utcnow())[:19])); con.commit()
def sold(con, sym, price, shares=None, now=None):
    con.execute(TABLE); t = live(con, sym); n = t['left'] if shares is None else float(shares)
    if not 0 < n <= t['left'] + 1e-6: raise SystemExit(f"only {t['left']:.2f} shares left")
    left = t['left'] - n; left = 0. if left < 1e-6 else left; con.execute('update my_trades set left=?, banked=banked+?, status=?, closed=? where id=?', (left, n*(float(price) - t['entry']), 'open' if left else 'closed', None if left else str(now or utcnow())[:19], t['id'])); con.commit()
def move(con, sym, stop): con.execute(TABLE); con.execute('update my_trades set stop=? where id=?', (float(stop), live(con, sym)['id'])); con.commit()
def known(con, fam, sym, sig):
    """The owner said what they did with this signal, so the tracker's own sell and closed messages are not needed."""
    con.execute(TABLE); return con.execute('select 1 from my_trades where fam=? and sym=? and signal=?', (fam, sym, sig)).fetchone() is not None
def count(con): con.execute(TABLE); return con.execute("select count(*) from my_trades where status='open'").fetchone()[0]

# ---------- prices ----------
def session(now):
    """Start of today's US session in UTC, or None outside 09:30-16:00 New York."""
    from monitor import CLOSED; ny = now.tz_localize('UTC').tz_convert('America/New_York'); d = ny.normalize().tz_localize(None)
    return None if d.dayofweek > 4 or d in CLOSED or not 9.5 <= ny.hour + ny.minute/60 < 16 else (d + pd.Timedelta(hours=9.5)).tz_localize('America/New_York').tz_convert('UTC').tz_localize(None)
def quarter_hours(sym, start, now):
    """15-minute bars (high, low, close) since `start`, today's session only. None when there is no live copy."""
    r = requests.get('https://fapi.binance.com/fapi/v1/klines', timeout=20, params=dict(symbol=sym.replace('-', '') + 'USDT', interval='15m', limit=100, startTime=int(start.tz_localize('UTC').timestamp()*1000)))
    if r.status_code == 400: return None
    r.raise_for_status(); k = r.json(); return pd.DataFrame([[float(v) for v in x[2:5]] for x in k], columns=['high', 'low', 'close'], index=pd.to_datetime([x[0] for x in k], unit='ms')).loc[:now]

# ---------- messages ----------
def check(t, bars, when):
    """[(event, title, lines)] for one trade, and the targets newly reached. bars start after the entry."""
    e, s = t['entry'], t['sym']; out, hit = [], {}; third = t['shares']/3; be = t['hit1']; n = 0
    for i, x in bars.iterrows():
        stop = max(t['stop'], e) if be and str(i) > be else t['stop']
        if x.low <= stop:
            flat = stop >= e - 1e-9; out.append(('even' if flat else 'stop', f"{'BREAKEVEN' if flat else 'STOP'} TOUCHED: {s}", [f"Price: {money(x.low)} low, your stop should be at {money(stop)}", 'Do: check in MT5 whether your trade closed, then tell me the price'])); break
        for k in (1, 2, 3):
            if t[f'hit{k}'] or k in hit or x.high < t[f'tp{k}']: continue
            hit[k] = str(i); n = min(third, t['left']); do = f'sell {n:.2f} shares (a third) and move your stop to your entry, {money(e)}' if k == 1 else f'sell another {n:.2f} shares (a third)' if k == 2 else 'sell what is left'
            out.append((f'tp{k}', f'TP{k} REACHED: {s}', [f"Price: {money(x.high)}, your TP{k} is {money(t[f'tp{k}'])} (+{PLAN[k-1]}R)", 'Careful: a gap can still take you out below your entry' if k == 1 else 'Reason: your plan of three targets', f'Do: {do}']))
            if k == 1: be = str(i)
    return out, hit
def rule(t, d):
    """The strategy's own sell rule on completed daily bars."""
    if t['fam'] in ('F3', 'G2') and d.index[-1] >= pd.Timestamp(t['opened']).normalize() and d.close.iloc[-1] < d.close.iloc[-50:].mean(): return f'closed below its 50-day average on {d.index[-1]:%a %d %b}'
    d = d[d.index >= pd.Timestamp(t['opened']).tz_localize('UTC').tz_convert('America/New_York').tz_localize(None).normalize()] if t['fam'] in HOLD else d
    if t['fam'] in HOLD: return f"held {HOLD[t['fam']]} trading days" if len(d) >= HOLD[t['fam']] else None

def update(con, now, daily=None, get=quarter_hours):
    """-> (alerts, problems). daily: {symbol: daily bars}, given once per new stock file."""
    con.execute(TABLE); out, bad = [], []; at = session(now)
    for t in con.execute("select * from my_trades where status='open'").fetchall():
        sym, op, B = t['sym'], pd.Timestamp(t['opened']), []
        if daily is not None and sym in daily:
            d = daily[sym]; why = rule(t, d); x = d.copy(); x.index = x.index + pd.Timedelta(hours=14.5); B.append(x[x.index >= op][['high', 'low', 'close']])
            if why: out.append((f"my|{t['id']}|rule", sym, f'SELL: {sym}', [f'~ {data.company(sym)}', f"~ Strategy: {NAME[t['fam']]} (unproven)", f'Reason: {why}', f"Do: sell your remaining {t['left']:.2f} shares at the next US open"]))
        if at is not None:
            try:
                q = get(sym, max(at, op), now)
                if q is not None and len(q) and .4 < q.close.iloc[-1]/t['entry'] < 2.5: B.append(q[q.index >= op])
            except (requests.RequestException, ValueError): bad.append(sym)
        for b in B:
            t = con.execute('select * from my_trades where id=?', (t['id'],)).fetchone(); ev, hit = check(t, b, now)
            for k, i in hit.items(): con.execute(f'update my_trades set hit{k}=? where id=?', (i, t['id']))
            out += [(f"my|{t['id']}|{k}" + (f"|{t['stop']:.2f}" if k == 'stop' else ''), sym, title, [f'~ {data.company(sym)}', *lines]) for k, title, lines in ev]
    con.commit(); return out, bad

def report(con):
    con.execute(TABLE); L = []
    for t in con.execute("select * from my_trades where status!='skipped' order by id"):
        risk = t['shares']*(t['entry'] - t['stop0']); L.append(f"{t['sym']} {t['status']}: {t['left']:.2f} of {t['shares']:.2f} shares, entry {money(t['entry'])}, stop {money(t['stop'])}, TP {money(t['tp1'])} / {money(t['tp2'])} / {money(t['tp3'])}, sold so far {t['banked']/risk:+.2f}R before costs")
    return '\n'.join(L) or 'No real trades recorded.'
if __name__ == '__main__':
    con = journal.connect(); a = sys.argv[1:]
    if a: dict(add=add, sold=sold, stop=move, skip=skip)[a[0]](con, a[1].upper().replace('.', '-'), *a[2:])
    print(report(con))
