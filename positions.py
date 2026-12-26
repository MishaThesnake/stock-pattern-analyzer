"""The owner's own positions as they reported them, long or short, any strategy or none. It only records and reminds: no access to the account, no orders.
  python positions.py add KO long 20 100 95 [take profit]     (qty, entry, stop)
  python positions.py stop NVDA 137        the stop moved          python positions.py target NVDA 160
  python positions.py closed NVDA 141.73   closed at this price
  python positions.py                      list, with the result if every stop is hit
PRICES: daily bars after each US close; live quotes in the US session through Twelve Data when that connection works. Never the broker's own quote."""
import json, pathlib, subprocess, sys
import pandas as pd
from falcon import data, journal
EXE = pathlib.Path.home()/'.composio/composio.exe'; ACCOUNT = 'prices'
TABLE = 'create table if not exists positions(id integer primary key, sym text, side integer, qty real, entry real, stop real, target real, added text, status text, exit real, closed text)'
m = lambda v: f'${v:,.2f}'
def utcnow(): return pd.Timestamp.now('UTC').tz_localize(None)
def one(con, sym):
    con.execute(TABLE); r = con.execute("select * from positions where sym=? and status='open'", (sym,)).fetchall()
    if len(r) != 1: raise SystemExit(f'{len(r)} open positions in {sym}')
    return r[0]
def add(con, sym, side, qty, entry, stop, target=None, now=None):
    con.execute(TABLE); s = dict(long=1, short=-1)[side.lower()]; qty, entry, stop = float(qty), float(entry), float(stop); target = float(target) if target else None
    if qty <= 0 or entry <= 0 or stop <= 0 or target and s*(target - stop) <= 0: raise SystemExit('check the numbers: the target must be on the winning side of the stop')
    if con.execute("select 1 from positions where sym=? and status='open'", (sym,)).fetchone(): raise SystemExit(f'{sym} is already open')
    con.execute('insert into positions(sym,side,qty,entry,stop,target,added,status) values(?,?,?,?,?,?,?,?)', (sym, s, qty, entry, stop, target, str(now or utcnow())[:19], 'open')); con.commit()
def move(con, sym, stop): con.execute('update positions set stop=? where id=?', (float(stop), one(con, sym)['id'])); con.commit()
def aim(con, sym, target): con.execute('update positions set target=? where id=?', (float(target), one(con, sym)['id'])); con.commit()
def closed(con, sym, price): con.execute("update positions set status='closed', exit=?, closed=? where id=?", (float(price), str(utcnow())[:19], one(con, sym)['id'])); con.commit()
def opened(con): con.execute(TABLE); return con.execute("select * from positions where status='open' order by id").fetchall()
def at(p, price): return p['side']*(price - p['entry'])*p['qty']

def touched(p, high, low):
    """'stop', 'target', 'both' or None for one bar."""
    bad, good = (low, high) if p['side'] > 0 else (high, low); s = p['side']*(bad - p['stop']) <= 0; t = p['target'] is not None and p['side']*(good - p['target']) >= 0
    return 'both' if s and t else 'stop' if s else 'target' if t else None

def quotes(syms):
    """{symbol: (high, low, last)} of today's US session, or {} when the feed does not answer."""
    try:
        r = subprocess.run([str(EXE), 'execute', 'TWELVE_DATA_BATCH_GET_QUOTES', '--account', ACCOUNT, '-d', json.dumps(dict(symbols=syms[:8]))], capture_output=True, text=True, encoding='utf-8', timeout=60, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)); out = {}
        for x in json.loads(r.stdout)['data']['results']:
            q = x.get('quote')
            if q and q.get('is_market_open') and str(q['datetime'])[:10] == str(pd.Timestamp.now('America/New_York').date()): out[x['symbol']] = (float(q['high']), float(q['low']), float(q['close']))
        return out
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError): return {}

def update(con, now, daily=None, live=None):
    """[(key, symbol, title, lines)] for stops and targets touched since the position (or its last stop) was recorded."""
    out = []
    for p in opened(con):
        s = p['sym']; since = pd.Timestamp(p['added']); bars = []
        if daily and s in daily: d = daily[s]; d = d[d.index + pd.Timedelta(hours=14.5) >= since]; bars += [(float(x.high), float(x.low), f'{i:%d %b}') for i, x in d.iterrows()]
        if live and s in live: bars.append((*live[s][:2], 'today'))
        for hi, lo, day in bars:
            k = touched(p, hi, lo)
            if not k: continue
            v = p['target'] if k == 'target' else p['stop']; what = {'stop': 'STOP TOUCHED', 'target': 'TARGET TOUCHED', 'both': 'STOP AND TARGET TOUCHED'}[k]; L = [f'~ {data.company(s)}', f"~ Your {'long' if p['side'] > 0 else 'short'}, {p['qty']:g} shares from {m(p['entry'])}", f'Range {day}: {m(lo)} to {m(hi)}']
            L += ['Both levels are inside this bar, so the order is unknown'] if k == 'both' else [f"Result there: {'+' if at(p, v) >= 0 else '-'}{m(abs(at(p, v)))} before costs, at {m(v)}"]
            out.append((f"pos|{p['id']}|{k}|{v:.2f}", s, f'{what}: {s}', L + ['Do: check whether your platform closed it, then tell me the price you got'])); break
    return out

def report(con):
    P = opened(con); L = [f"{p['sym']} {'long' if p['side'] > 0 else 'short'} {p['qty']:g} at {m(p['entry'])}, stop {m(p['stop'])} ({at(p, p['stop']):+.2f})" + (f", target {m(p['target'])} ({at(p, p['target']):+.2f})" if p['target'] else ', no target') for p in P]
    return '\n'.join(L + [f"If every stop is hit: {sum(at(p, p['stop']) for p in P):+.2f} before costs"]) if P else 'No open positions.'
if __name__ == '__main__':
    con = journal.connect(); a = sys.argv[1:]
    if a: dict(add=add, stop=move, target=aim, closed=closed)[a[0]](con, a[1].upper().replace('.', '-'), *a[2:])
    print(report(con))
