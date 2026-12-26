import sqlite3
import pandas as pd, pytest, requests
import monitor, my_trades as t, paper_r2
T = pd.Timestamp; OPEN = T('2026-12-21 14:31'); NOW = T('2026-12-21 18:00')
@pytest.fixture
def con():
    c = sqlite3.connect(':memory:'); c.row_factory = sqlite3.Row; c.execute(monitor.TABLE); paper_r2.save(c, 'ftmo', [dict(fam='F3', sym='AMD', signal='2026-12-18', status='pending', ref=100., dist=10., stop=90., due=None)], T('2026-12-20')); t.add(c, 'AMD', 100, 90, 9, now=OPEN); return c
def bars(*x, start='2026-12-21 15:00'): return lambda *a: pd.DataFrame(x, columns=['high', 'low', 'close'], index=pd.date_range(start, periods=len(x), freq='15min'))
def events(c, get, now=NOW, daily=None): return [(k.split('|')[2], ti) for k, _, ti, _ in t.update(c, now, daily, get)[0]]
def test_targets_and_strategy_come_from_the_fill(con):
    r = t.live(con, 'AMD'); assert (r['tp1'], r['tp2'], r['tp3'], r['fam'], r['signal']) == (120, 140, 160, 'F3', '2026-12-18')
def test_tp1_then_breakeven_in_order_and_once(con):
    assert events(con, bars((121, 119, 120))) == [('tp1', 'TP1 REACHED: AMD')]; assert events(con, bars((121, 119, 120))) == []
    assert events(con, bars((121, 119, 120), (119, 99.5, 101))) == [('even', 'BREAKEVEN TOUCHED: AMD')]
def test_a_dip_to_the_entry_before_tp1_is_not_breakeven(con): assert events(con, bars((105, 99, 101), (121, 110, 120))) == [('tp1', 'TP1 REACHED: AMD')]
def test_stop(con): assert events(con, bars((101, 89, 95))) == [('stop', 'STOP TOUCHED: AMD')]
def test_prices_before_the_entry_are_ignored(con): assert events(con, bars((130, 80, 100), start='2026-12-21 14:30')) == []
def test_tp1_message_says_what_to_do(con): m = t.update(con, NOW, None, bars((121, 119, 120)))[0][0]; assert m[3][-1].startswith('Do: sell 3.00 shares') and 'move your stop to your entry, $100.00' in m[3][-1]
def test_partial_sales_and_result(con):
    t.sold(con, 'AMD', 120, 3); t.move(con, 'AMD', 100); assert '6.00 of 9.00 shares' in t.report(con) and '+0.67R' in t.report(con); t.sold(con, 'AMD', 100); assert t.count(con) == 0 and 'closed' in t.report(con)
    with pytest.raises(SystemExit): t.sold(con, 'AMD', 100)
def test_bad_input_is_refused(con):
    for a in ((100, 101, 5), (100, 90, 0)):
        with pytest.raises(SystemExit): t.add(con, 'V', *a)
def test_sell_rule_uses_days_held_and_the_50_day_average(con):
    i = pd.bdate_range(end='2026-12-28', periods=80); d = pd.DataFrame(dict(high=101., low=99., close=100.), index=i); r = dict(t.live(con, 'AMD')); assert t.rule(r, d) is None; d.iloc[-1, 2] = 95; assert 'below its 50-day' in t.rule(r, d); assert t.rule(r, d.loc[:'2026-12-18']) is None
    assert t.rule(r | dict(fam='F1'), d) == 'held 5 trading days' if len(d.loc['2026-12-21':]) >= 5 else t.rule(r | dict(fam='F1'), d) is None; assert t.rule(r | dict(fam='F1'), d.loc[:'2026-12-24']) is None
def test_session_hours_and_holidays(): assert t.session(T('2026-12-21 14:29')) is None and t.session(NOW) == T('2026-12-21 14:30') and t.session(T('2026-12-21 21:00')) is None and t.session(T('2026-12-25 16:00')) is None
def test_a_dead_feed_is_reported_and_warns_after_an_hour(con, monkeypatch):
    def dead(*a): raise requests.ConnectionError
    assert t.update(con, NOW, None, dead) == ([], ['AMD']); real = t.update; monkeypatch.setattr(t, 'update', lambda c, n, d: real(c, n, d, dead)); st = dict(stock_file='a', mine_file='a', mine_ok=0); monitor.mine(con, st, NOW); assert 'AMD' in st['mine_error'] and con.execute("select count(*) from alerts where kind='trouble'").fetchone()[0] == 1
def test_the_tracker_stays_quiet_about_a_trade_owner_reported(con):
    paper_r2.save(con, 'ftmo', [dict(fam='F3', sym='AMD', signal='2026-12-18', status='open', entry_at='2026-12-21', entry=100., stop=90., dist=10., R=0., due='close under the 50-day average')], T('2026-12-20')); st = dict(stock_file='a', r2_file='a'); monitor.paper_stocks(con, st); assert st['r2_error'] is None and con.execute('select count(*) from alerts').fetchone()[0] == 0
    con.execute('delete from my_trades'); monitor.paper_stocks(con, st); assert con.execute('select title from alerts').fetchone()[0] == 'SELL: AMD'
def test_it_cannot_trade(): s = open(t.__file__, encoding='utf-8').read(); assert 'MetaTrader' not in s and 'order_send' not in s and 'requests.post' not in s
def test_a_coin_with_the_same_ticker_is_ignored(con): assert events(con, bars((.02, .01, .015))) == []
