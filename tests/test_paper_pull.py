"""The pullback paper tracker gives the backtest's trades, also when days arrive one by one."""
import numpy as np, pandas as pd
import paper_pull as p
from test_paper_r2 import world, db
W = world(n=620); A = W['close'].index[420]; cut = lambda n: {k: v.iloc[:n] for k, v in W.items()}
def test_rule_is_the_tested_one():
    F, s, leave, _ = p.rule(W); S, X, atr, kw, _ = p.Q['new_rules'](F)['STOCH']; pd.testing.assert_frame_equal(s, S); pd.testing.assert_frame_equal(leave, X); assert atr == 'atr' and kw == dict(k=p.K, hold=p.HOLD, per=p.PER, slots=p.SLOTS)
def test_same_trades_as_the_backtest():
    F, s, leave, _ = p.rule(W); S = s.to_numpy(float).copy(); S[:420] = np.nan; days = W['close'].index; P = [F[k].to_numpy(float) for k in ('open', 'low', 'close')] + [days.values.astype('datetime64[D]').astype(np.int64)]
    want = sorted((str(days[x[1]].date()), round(x[2], 9)) for x in p.Q['simulate'](P, F['atr'].to_numpy(float), p.Q['order'](S), leave.to_numpy(bool), p.K, p.HOLD, p.PER, p.SLOTS)); got = sorted((x['entry_at'], round(x['R'], 9)) for x in p.replay(W, A) if x['status'] in ('open', 'closed')); assert len(want) > 60 and got == want
def test_day_by_day_equals_one_look_back(monkeypatch):
    monkeypatch.setattr(p, 'START', A); monkeypatch.setattr(p.r2, 'opens', lambda d: pd.Timestamp(d) + pd.offsets.BDay(1) + pd.Timedelta(hours=14)); monkeypatch.setattr(p.r2, 'listed', lambda: {f'S{k}' for k in range(30)}); con = db()
    for n in range(421, 500): p.update(con, cut(n)['close'].index[-1] + pd.Timedelta(hours=23), cut(n))
    for book, only in (('pull', p.r2.listed()), ('pull_all', None)):
        want = {(x['sym'], x['signal']): round(x['R'], 9) for x in p.replay(cut(499), A, only) if x['status'] == 'closed'}; T = con.execute("select sym, signal, R, late from paper_r2 where book=? and status='closed'", (book,)).fetchall(); assert len(want) > 5 and {(r[0], r[1]): round(r[2], 9) for r in T} == want and not any(r[3] for r in T)
    assert con.execute("select count(*) from paper_r2 where status='revised'").fetchone()[0] == 0 and 'closed' in p.report(con)
def test_silent_and_places_nothing():
    s = open(p.__file__, encoding='utf-8').read(); assert 'notify' not in s and 'order_send' not in s and 'requests' not in s
def test_a_fault_never_stops_the_monitor_and_runs_once_per_file(monkeypatch):
    import monitor; monkeypatch.setattr(monitor, 'log', lambda t: None); st = dict(stock_file='a'); n = []
    def bad(con): raise RuntimeError
    monkeypatch.setattr(p, 'update', bad); monitor.paper_pullback(db(), st); assert st['pull_error'] == 'RuntimeError' and 'pull_file' not in st
    monkeypatch.setattr(p, 'update', lambda con: n.append(1) or W); monitor.paper_pullback(db(), st); monitor.paper_pullback(db(), st); assert len(n) == 1 and st['pull_error'] is None
def test_scoreboard_counts_only_the_ftmo_book():
    import forward; con = db(); p.r2.ready(con); [con.execute("insert into paper_r2(book,fam,sym,signal,late,status,entry,R) values(?,'P1','AMD','2026-12-24',0,'closed',1,?)", x) for x in (('pull', .5), ('pull_all', 9.))]; b = forward.board(con).set_index('id'); assert b.loc['P1', 'closed'] == 1 and b.loc['P1', 'live_R'] == .5
