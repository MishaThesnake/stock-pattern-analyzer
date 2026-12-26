"""SQLite journal. Paper outcomes are replayed with the backtest's own Position class; real fills are logged separately.
CLI: python -m falcon.journal fill <signal id> <entry> <stop> [exit]   |   python -m falcon.journal list"""
import pathlib, sqlite3, sys
import pandas as pd
from .engine import Position, order
DB = pathlib.Path(__file__).resolve().parent.parent/'data/journal.db'
SCHEMA = '''create table if not exists signals(id integer primary key, signal_date text, logged_at text, sym text, cls text, strat text, grade text,
 plan_entry real, plan_stop real, status text, entry_date text, entry real, stop real, exit_date text, exit real, why text, R real, unique(signal_date, sym, strat));
create table if not exists fills(signal_id integer primary key references signals(id), entry real, stop real, exit real, note text);'''

def connect(path=DB):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True); c = sqlite3.connect(path); c.row_factory = sqlite3.Row; c.executescript(SCHEMA); return c

def follow(book, strat, date, full=False):
    """Replay one signal on the bars available now. full=True returns the Position too (None before entry)."""
    r, p = _replay(book, strat, date); return (r, p) if full else r

def _replay(book, strat, date):
    i = book.idx.get(pd.Timestamp(date))
    if i is None: return dict(status='no data'), None
    if i + 1 >= len(book.f): return dict(status='pending'), None
    lim, dist = order(strat, book.bar(i)); b = book.bar(i+1); D = book.f.index; e = b['open'] if lim is None else min(b['open'], lim)
    if lim is not None and b['low'] > lim: return dict(status='not filled'), None
    p = Position(book.sym, book.cls, strat, D[i+1], e, e - dist(e)); p.step(D[i+1], b, True, lim is not None and b['open'] > lim)
    for j in range(i+2, len(D)):
        if p.done: break
        p.step(D[j], book.bar(j))
    r = dict(status='closed' if p.done else 'open', entry_date=str(p.date.date()), entry=p.entry, stop=p.stop, R=p.R if p.done else p.value(p.close)/(p.units*p.r))
    if p.done: r |= dict(exit_date=str(p.done.date()), exit=p.exit, why=p.why)
    return r, p

def update(con, books):
    for s in con.execute("select * from signals where status in ('pending','open','no data')").fetchall():
        if s['sym'] not in books: continue
        r = follow(books[s['sym']], s['strat'], s['signal_date'])
        con.execute(f"update signals set {','.join(k+'=?' for k in r)} where id=?", (*r.values(), s['id']))
    con.commit()

def log(con, sig):
    if con.execute("select 1 from signals where sym=? and status in ('pending','open') limit 1", (sig['sym'],)).fetchone(): return False
    n = con.execute(f"insert or ignore into signals({','.join(sig)},status,logged_at) values({','.join('?'*len(sig))},'pending',datetime('now'))", tuple(sig.values())).rowcount
    con.commit(); return n > 0

if __name__ == '__main__':
    con = connect(); a = sys.argv[1:]
    if a[:1] == ['fill']:
        con.execute('insert or replace into fills(signal_id,entry,stop,exit) values(?,?,?,?)', (int(a[1]), *map(float, a[2:4]), float(a[4]) if len(a) > 4 else None)); con.commit(); print('saved')
    else: print(pd.read_sql('select id,signal_date,sym,strat,grade,status,entry,stop,exit,round(R,2) R from signals order by id desc limit 40', con).to_string(index=False))
