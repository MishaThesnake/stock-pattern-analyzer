import numpy as np, pandas as pd
import monitor, rank, scan
from falcon import journal, trend
from falcon.engine import Book
from test_monitor import found, con, alerts, NOW

def bk(s, cls, c): i = pd.date_range('2025-01-01', periods=len(c)); return Book(s, cls, pd.DataFrame(dict(open=c, high=c, low=c, close=c), i))
def test_mark_uses_bitcoin_and_the_share_line_and_blocks_when_unknown():
    up, dn = np.linspace(100, 200, 300), np.linspace(200, 100, 300); i = pd.date_range('2025-01-01', periods=300)
    B = trend.mark({'BTCUSD': bk('BTCUSD', 'crypto', dn), 'ETHUSD': bk('ETHUSD', 'crypto', up), 'AAPL': bk('AAPL', 'stock', dn), 'XAUUSD': bk('XAUUSD', 'metal', dn)}, pd.Series(up, i))
    ok = {s: trend.ok(b.f.iloc[-1], b.cls) for s, b in B.items()}; assert ok == dict(BTCUSD=False, ETHUSD=False, AAPL=True, XAUUSD=True)
    assert not B['AAPL'].f.mkt_ok.iloc[:199].any() and B['AAPL'].f.mkt_ok.iloc[199:].all()          # no average yet = no buys
    assert not trend.mark({'ETHUSD': bk('ETHUSD', 'crypto', up)})['ETHUSD'].f.mkt_ok.any() and not trend.ok(pd.Series(dict(close=1.)), 'crypto')
    old = trend.mark({'AAPL': bk('AAPL', 'stock', up)}, pd.Series(up, i).iloc[:280])['AAPL']; assert not trend.ok(old.f.iloc[-1], 'stock')          # a market line that stopped weeks ago
def test_past_days_do_not_use_later_prices():
    c = np.r_[np.linspace(100, 200, 200), np.linspace(200, 50, 100)]; a = trend.mark({'BTCUSD': bk('BTCUSD', 'crypto', c)})['BTCUSD'].f.mkt_ok; b = trend.mark({'BTCUSD': bk('BTCUSD', 'crypto', c[:220])})['BTCUSD'].f.mkt_ok; assert (a.iloc[:220] == b).all()
def test_scanner_and_rank_block_a_full_setup():
    _, f, _ = found(); f.index = f.index + (pd.Timestamp.now().normalize() - pd.Timedelta(days=1) - f.index[-1]); B = {'X': Book('X', 'crypto', f)}; rows, skip, _ = scan.find(B); assert len(rows) == 1 and not skip
    d, _ = rank.ranked('crypto', B); assert d.grade[0] == 'C' and d.entry.notna()[0]
    f['mkt_ok'] = False; rows, skip, _ = scan.find(B); assert not rows and 'market trend is down' in skip[0]
    d, _ = rank.ranked('crypto', B); assert d.grade[0] == 'F' and d.entry.isna()[0]
def test_no_near_alert_when_the_trend_is_down(con, monkeypatch):
    called = []; monkeypatch.setattr(monitor.scan, 'table', lambda: called.append(1)); monitor.watch(con, None, 'X', 'crypto', NOW, up=False); assert not called
