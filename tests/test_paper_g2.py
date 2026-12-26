"""Live paper tracker of round 3's G2: the tested rule, the right report day, growth from one filing, no messages or orders."""
import sqlite3
import numpy as np, pandas as pd, pytest
import paper_g2 as g, paper_r2 as p
from test_paper_r2 import W, db
def rep_frame(F): r = np.random.default_rng(2); c = F['close']; return pd.DataFrame(r.random(c.shape) < .05, c.index, c.columns)
def test_same_signals_and_settings_as_round_3():
    pytest.importorskip('numba'); import sys; sys.path[:0] = ['research/round3', 'research/round2']; import run3
    F = p.lib.feats(W, 'stock'); rep = rep_frame(F); z = F['close']*0; sc, kw = run3.rule(F | dict(rep=rep, rev=z, eps=z, sue=z), 'G2', (.10, -99, 20, 1), True); mine = g.rule(F, rep); assert mine.notna().sum().sum() > 50; pd.testing.assert_frame_equal(mine, sc); assert kw == g.KW
    assert pd.read_csv('reports/round3_summary.csv').set_index('fam').cfg['G2'] == str((g.REV, -99, 20, 1))
def test_first_session_after_a_report():
    d = pd.DatetimeIndex(['2026-12-17', '2026-12-18', '2026-12-21']); s = lambda t: g.session(pd.Timestamp(t, tz='UTC'), d)
    assert s('2026-12-17 12:00') == d[0] and s('2026-12-17 21:05') == d[1] and s('2026-12-18 21:05') == d[2] and s('2026-12-17 18:00') == d[0] and s('2026-12-21 22:00') is None
def test_only_earnings_filings_count():
    f = dict(acceptanceDateTime=['2026-12-17T21:05:00.000Z']*3, form=['8-K', '8-K', '10-Q'], items=['2.02,9.01', '5.02', '']); assert len(g.releases(dict(filings=dict(recent=f)))) == 1
def test_growth_uses_one_filing_and_the_right_period():
    v = lambda a, s, e, x: dict(accn=a, start=s, end=e, val=x); f = [v('N', '2026-07-01', '2026-09-30', 120), v('N', '2025-07-01', '2025-09-30', 100), v('N', '2026-01-01', '2026-09-30', 900), v('OLD', '2025-07-01', '2025-09-30', 60)]; e = pd.Timestamp('2026-09-30')
    assert g.change(f, 'N', e, 91) == pytest.approx(.2) and g.change(f, 'OLD', e, 91) is None and g.change(f[:1], 'N', e, 91) is None and g.change([v('N', '2026-07-01', '2026-09-30', 1), v('N', '2025-07-01', '2025-09-30', -2)], 'N', e, 91) == pytest.approx(1.5)
def test_unread_share_is_not_withdrawn_and_nothing_is_sent(monkeypatch):
    b = p.bench(W); F = {k: v.iloc[:b.real+1] for k, v in b.F.items()}; last = b.days[b.real]; none = pd.DataFrame(False, F['close'].index, F['close'].columns); s = next(x for x in b.names if F['close'][x].iloc[-1] >= 1.02*F['close'][x].iloc[-2] and 3*F['atr'][x].iloc[-1] < .5*F['close'][x].iloc[-1]); rep = none.copy(); rep.at[last, s] = True
    monkeypatch.setattr(g, 'START', last); monkeypatch.setattr(g, 'ciks', lambda n: {}); monkeypatch.setattr(p, 'listed', lambda: set(b.names)); now = last + pd.Timedelta(hours=23); con = db(); st = lambda: [tuple(r) for r in con.execute("select sym, status, late from paper_r2 where book='g2'")]
    monkeypatch.setattr(g, 'reports', lambda n, d, hours=6: (rep.copy(), {}, [])); g.update(con, b, now); assert st() == [(s, 'pending', 0)]
    monkeypatch.setattr(g, 'reports', lambda n, d, hours=6: (none.copy(), {}, [s])); g.update(con, b, now); assert st() == [(s, 'pending', 0)]
    monkeypatch.setattr(g, 'reports', lambda n, d, hours=6: (none.copy(), {}, [])); g.update(con, b, now); assert st() == [(s, 'revised', 0)]; assert p.messages(con, now) == [] and 'G2' in g.report(con)
    monkeypatch.setattr(g, 'reports', lambda n, d, hours=6: (none.copy(), {}, list(n))); pytest.raises(RuntimeError, g.update, con, b, now)
    t = open(g.__file__, encoding='utf-8').read(); assert 'import notify' not in t and 'order_send' not in t
def test_a_fault_stays_in_the_monitor(monkeypatch):
    import monitor; monkeypatch.setattr(monitor, 'log', lambda t: None); monkeypatch.setattr(p, 'panel', lambda: 1/0); st = dict(stock_file='a'); monitor.paper_growth(db(), st); assert st['g2_error'] == 'ZeroDivisionError' and 'g2_file' not in st
def trade(con, status, **k): p.save(con, 'g2', [dict(fam='G2', sym='AMD', signal='2026-12-18', status=status, ref=500., dist=50., stop=450., due=None) | k], pd.Timestamp('2026-12-20')); g.ready(con); con.execute("insert or ignore into paper_g2(sym,signal,reported) values('AMD','2026-12-18','')"); con.execute('update paper_g2 set mkt=1')
def test_messages_follow_the_growth(monkeypatch):
    import monitor; con = db(); con.execute(monitor.TABLE); now = pd.Timestamp('2026-12-20'); trade(con, 'pending'); m = g.messages(con, now); assert len(m) == 1 and 'UNPROVEN' in m[0][3] and 'Check the press release' in m[0][4] and 'growth after earnings' in m[0][4] and p.messages(con, now) == []
    monitor.send_signals(con, m); con.execute('update paper_g2 set rev=.3, eps=.4'); m = g.messages(con, now); assert 'sales +30%, profit per share +40%' in m[0][4]; monitor.send_signals(con, m)
    con.execute('update paper_g2 set rev=.02, eps=.4'); m = g.messages(con, now); assert [x[0][-6:] for x in m] == ['cancel']; monitor.send_signals(con, m); monitor.send_signals(con, m); assert [r[0] for r in con.execute('select title from alerts')] == ['UNPROVEN BUY: AMD', 'SIGNAL WITHDRAWN: AMD']
def test_weak_growth_from_the_start_sends_nothing():
    import monitor; con = db(); con.execute(monitor.TABLE); trade(con, 'pending'); con.execute('update paper_g2 set rev=.02, eps=.4'); monitor.send_signals(con, g.messages(con, pd.Timestamp('2026-12-20'))); assert con.execute('select count(*) from alerts').fetchone()[0] == 0
def test_own_g2_trade_is_found_and_has_its_sell_rule():
    import my_trades as t; con = db(); trade(con, 'pending'); t.add(con, 'AMD', 500, 450, 1, now=pd.Timestamp('2026-12-21 15:00')); x = t.live(con, 'AMD'); assert x['fam'] == 'G2'; i = pd.bdate_range('2026-10-01', '2026-12-28'); up = pd.DataFrame(dict(close=np.arange(len(i)) + 400.), i); assert t.rule(x, up) is None; up.iloc[-1] = 300.; assert 'below its 50-day' in t.rule(x, up); k = pd.bdate_range('2026-10-01', '2027-02-01'); assert 'held 20' in t.rule(x, pd.DataFrame(dict(close=np.arange(len(k)) + 400.), k))

def test_a_falling_market_sends_no_buy_but_keeps_the_log():
    con = db(); trade(con, 'pending'); now = pd.Timestamp('2026-12-20'); assert g.messages(con, now)
    for v in ('0', 'null'): con.execute(f'update paper_g2 set mkt={v}'); assert g.messages(con, now) == []
    assert con.execute("select status from paper_r2 where book='g2'").fetchone()[0] == 'pending'
