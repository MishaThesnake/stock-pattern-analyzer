"""The 70% paper tracker: same trades when days arrive one by one, its limits hold, silent, and counted once on the scoreboard. research/stress/win70_paper_check.py compares it with the backtest on real data."""
import numpy as np, pandas as pd, pytest
import paper_win70 as p
from test_paper_r2 import world, db
W = world(n=620); A = W['close'].index[420]; cut = lambda n: {k: v.iloc[:n] for k, v in W.items()}
def test_limits_and_wins():
    t = pd.DataFrame(p.replay(W, A)); c = t[t.status == 'closed']; assert len(c) > 20 and set(c.fam) == {'RSI2', 'DIP', 'STOCH'}
    for d in W['close'].index[421:]: d = str(d.date()); on = t[(t.entry_at <= d) & ~(t.exit_at < d)]; assert len(on) <= p.CAP and on.sym.is_unique
    sold = c[c.why.notna()]; assert len(sold) and 'RSI2' not in set(sold.fam) and (sold.R > 0).all() and (sold.stop >= sold.entry - 1e-9).all()
def test_day_by_day_equals_one_look_back(monkeypatch):
    monkeypatch.setattr(p, 'START', A); monkeypatch.setattr(p.r2, 'opens', lambda d: pd.Timestamp(d) + pd.offsets.BDay(1) + pd.Timedelta(hours=14)); F = {f'S{k}' for k in range(30)}; monkeypatch.setattr(p.r2, 'listed', lambda: F); con = db()
    for n in range(421, 500): p.update(con, cut(n)['close'].index[-1] + pd.Timedelta(hours=23), cut(n))
    want = {(x['fam'], x['sym'], x['signal']): round(x['R'], 9) for x in p.replay(cut(499), A, F) if x['status'] == 'closed'}; T = con.execute("select fam, sym, signal, R, late from paper_r2 where status='closed'").fetchall()
    assert len(want) > 10 and {tuple(r)[:3]: round(r[3], 9) for r in T} == want and not any(r[4] for r in T); assert '% wins' in p.report(con)
def test_silent_and_places_nothing(): s = open(p.__file__, encoding='utf-8').read(); assert 'notify' not in s and 'order_send' not in s and 'requests' not in s
def test_a_fault_never_stops_the_monitor_and_runs_once_per_file(monkeypatch):
    import monitor; monkeypatch.setattr(monitor, 'log', lambda t: None); st = dict(stock_file='a'); n = []
    def bad(con): raise RuntimeError
    monkeypatch.setattr(p, 'update', bad); monitor.paper_win70(db(), st); assert st['win70_error'] == 'RuntimeError' and 'win70_file' not in st
    monkeypatch.setattr(p, 'update', lambda con: n.append(1) or W); monitor.paper_win70(db(), st); monitor.paper_win70(db(), st); assert len(n) == 1 and st['win70_error'] is None
def test_scoreboard_counts_it_as_one_strategy():
    import forward; con = db(); p.r2.ready(con); [con.execute("insert into paper_r2(book,fam,sym,signal,late,status,entry,R) values('win70',?,'AMD',?,0,'closed',1,?)", x) for x in (('DIP', '2026-12-24', .5), ('RSI2', '2026-12-28', .1))]; b = forward.board(con).set_index('id'); assert b.loc['W1', 'closed'] == 2 and abs(b.loc['W1', 'live_R'] - .3) < 1e-9 and b.loc['P1', 'closed'] == 0
