import sqlite3
import numpy as np, pandas as pd, pytest
import paper_gold as g
from falcon import fx
from tests.test_fx import H
C = dict(side=.02, swap=.02); X = pd.Timestamp('2000-01-01')
def db(): c = sqlite3.connect(':memory:'); c.row_factory = sqlite3.Row; return c

def test_same_trades_as_the_backtest():
    f = g.frame(H); a = [x for x in g.replay(f, X, C) if x['status'] == 'closed']; b = fx.trades(f, fx.momentum(f)[g.RULE], g.EXIT, C); assert len(b) > 10 and len(a) == len(b)
    np.testing.assert_allclose([x['R'] for x in a], [x[2] for x in b]); assert [x['entry_at'] for x in a] == [str(f.d.index[x[0]]) for x in b]

def test_live_updates_give_the_same_record_as_one_look_back():
    end = H.index[-1]; cuts = pd.date_range(end - pd.Timedelta(days=150), end, freq='13h'); con = db(); closed = {}
    for c in cuts:
        h = H[H.index <= c]; g.save(con, g.replay(g.frame(h), X, C), c)
        for r in con.execute("select * from paper_gold where status='closed'"): assert closed.setdefault(r['signal'], tuple(r)) == tuple(r)
    want = [x for x in g.replay(g.frame(H[H.index <= cuts[-1]]), X, C) if x['status'] == 'closed']; assert want and {x['signal'] for x in want} == set(closed)
    np.testing.assert_allclose([x['R'] for x in want], [r['R'] for r in con.execute("select R from paper_gold where status='closed' order by signal")])

def test_unfinished_bars_are_never_used():
    for n in (1, 2, 3, 5): h = H[:-n]; f = g.frame(h); assert g.utc(f.d.index[-1]) <= h.index[-1] + pd.Timedelta(hours=1)

def test_nothing_before_the_start_and_no_orders():
    f = g.frame(H); assert g.replay(f, f.d.index[-1] + pd.Timedelta(days=9), C) == []
    s = open(g.__file__, encoding='utf-8').read(); assert 'notify' not in s and 'order_send' not in s and 'requests.post' not in s

def test_late_flag():
    con = db(); now = g.utc('2026-12-22 08:00'); g.save(con, [dict(signal='2026-12-22 08:00:00', status='pending', stop=1.), ], now + pd.Timedelta(hours=1)); g.save(con, [dict(signal='2026-12-22 08:00:00', status='pending', stop=1.), dict(signal='2026-12-22 12:00:00', status='pending', stop=1.)], now + pd.Timedelta(hours=20)); assert [r['late'] for r in con.execute('select late from paper_gold order by signal')] == [0, 1]

def test_a_fault_here_does_not_stop_the_monitor(monkeypatch):
    import monitor; now = pd.Timestamp('2026-12-22 10:05'); monkeypatch.setattr(monitor, 'log', lambda t: None); st = {}
    def bad(con): raise RuntimeError
    monkeypatch.setattr(g, 'update', bad); monitor.paper(None, st, now); assert st == {'gold_error': 'RuntimeError'}
    n = []; monkeypatch.setattr(g, 'update', lambda con: n.append(1) or g.frame(H)); monitor.paper(None, st, now); monitor.paper(None, st, now); assert len(n) == 1 and st['gold_error'] is None
