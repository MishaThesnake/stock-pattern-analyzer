import time
import numpy as np, pandas as pd, pytest
import monitor, scan
from falcon import journal, notify
from falcon.engine import Book
from falcon.strategies import features
from test_engine import fake
T = pd.Timestamp; NOW = T('2026-12-21')

def found(cls='crypto', st='trend'):
    """Made-up prices cut at their first signal: (all bars, features up to the signal, its row)."""
    for seed in range(40):
        d = fake(seed=seed, n=700, drift=.002); rs = pd.Series(.9, d.index) if cls == 'stock' else None; f = features(d, cls, rs); i = [k for k in np.flatnonzero(f[st]) if k > 300]
        if i: return d, features(d.iloc[:i[0]+1], cls, rs).assign(mkt_ok=True), i[0]
    raise AssertionError('no signal')

@pytest.fixture
def con(tmp_path, monkeypatch):
    monkeypatch.setattr(monitor, 'ROOT', tmp_path); monkeypatch.setattr(monitor, 'LOG', tmp_path/'m.log'); return journal.connect(tmp_path/'j.db')

def alerts(con): con.execute(monitor.TABLE); return con.execute('select * from alerts order by created').fetchall()

def test_confirmed_once_with_every_field_and_a_chart(con):
    _, f, _ = found(); B = {'X': Book('X', 'crypto', f)}; rows, _, _ = scan.find(B, f.index[-1])
    for _ in range(3): monitor.confirmed(con, B, rows, {'X': rows[0]['plan_entry']}, NOW)
    a = alerts(con); assert len(a) == 1 and a[0]['state'] == 'new' and monitor.pathlib.Path(a[0]['chart']).stat().st_size > 20000
    for w in ('Strategy:', 'Direction: BUY', 'Entry:', '| Stop loss |', 'Take profit:', 'Risk to reward:', 'Score: 7 of 7', 'Reason:', 'Invalid if:'): assert w in a[0]['body'], w

@pytest.mark.parametrize('move', [.6, -1.1, None])
def test_missed_entries_are_not_sent(con, move):
    _, f, _ = found(); B = {'X': Book('X', 'crypto', f)}; rows, _, _ = scan.find(B, f.index[-1]); r = rows[0]; p = {} if move is None else {'X': r['plan_entry'] + move*(r['plan_entry'] - r['plan_stop'])}
    monitor.confirmed(con, B, rows, p, NOW); assert [x['state'] for x in alerts(con)] == ['missed'] and monitor.deliver(con, lambda *x: 1/0, lambda *x: 1/0, 'telegram') == 0

def test_stock_alert_only_before_the_us_open(con):
    _, f, _ = found('stock', 'rsi2dip'); day = f.index[-1]; B = {'S': Book('S', 'stock', f)}; rows, _, _ = scan.find(B, day)
    monitor.confirmed(con, B, rows, {}, monitor.us_open(day) - pd.Timedelta(hours=1)); assert alerts(con)[0]['state'] == 'new' and 'buy limit' in alerts(con)[0]['body']
    con.execute('delete from alerts'); con.execute('delete from signals'); monitor.confirmed(con, B, rows, {}, monitor.us_open(day)); assert alerts(con)[0]['state'] == 'missed'

def test_next_session_skips_weekends_and_holidays():
    assert monitor.next_session(T('2026-12-24')) == T('2026-12-28') and monitor.us_open(T('2026-12-18')) == T('2026-12-21 14:30')

def test_watch_is_marked_unconfirmed_and_does_not_repeat(con):
    d, f, i = found()
    for _ in range(3): monitor.watch(con, f, 'X', 'crypto', NOW)
    a = alerts(con); assert len(a) == 1 and 'NOT a trade yet' in a[0]['body'] and 'not finished' in a[0]['body']
    far = d.iloc[:i+1].copy(); far.iloc[-1, :4] = far.high.iloc[-21:-1].max()*.5; monitor.watch(con, features(far, 'crypto'), 'Y', 'crypto', NOW); assert len(alerts(con)) == 1

def test_undelivered_alert_is_retried_then_marked_failed(con):
    pops = []; pop = lambda *a: pops.append(1) or True; state = lambda: {a['key']: a['state'] for a in alerts(con)}; monitor.add(con, 'k', 'watch', 'X', 't', 'b')
    assert monitor.deliver(con, lambda *a: False, pop, 'telegram') == 0 and state()['k'] == 'new'
    assert monitor.deliver(con, lambda *a: True, pop, 'telegram') == 1 and state()['k'] == 'sent' and len(pops) == 1
    monitor.add(con, 'k2', 'watch', 'X', 't', 'b'); con.execute('update alerts set created=? where key=?', (time.time() - 7*3600, 'k2')); monitor.deliver(con, lambda *a: False, pop, 'telegram'); assert state()['k2'] == 'failed'

def test_open_paper_trade_sends_each_exit_alert_once(con):
    d, _, i = found(); journal.log(con, dict(signal_date=str(d.index[i].date()), sym='X', cls='crypto', strat='trend', grade='C', plan_entry=1., plan_stop=.9))
    for j in range(i+2, min(i+250, len(d))): monitor.manage(con, {'X': Book('X', 'crypto', features(d.iloc[:j], 'crypto'))})
    t = [a['title'] for a in alerts(con)]; assert any(x.startswith('CLOSED') for x in t) and len({x.split(':')[0] for x in t}) == len(t)

def test_settings_and_no_trading_code(tmp_path):
    p = tmp_path/'.env'; p.write_text('# x\nNTFY_TOPIC="abc"\n'); assert notify.channel(notify.settings(p)) == 'ntfy' and notify.channel({}) is None
    src = open('monitor.py', encoding='utf-8').read() + open('falcon/notify.py', encoding='utf-8').read(); assert 'MetaTrader5' not in src and 'order_send' not in src
