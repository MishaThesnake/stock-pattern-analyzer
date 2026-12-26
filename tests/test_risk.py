import sqlite3
import pandas as pd
import monitor, my_trades, paper_r2, positions
from falcon import risk

def db(): c = sqlite3.connect(':memory:'); c.row_factory = sqlite3.Row; return c

def test_size():
    assert risk.line('A+', 10) == risk.line('C', 10) == 'Your risk: 0.75% of the account, 7.50 shares per $10,000'          # 7.5 x $10 = $75
    assert 'none' in risk.line('D')

def test_count_and_limit():
    con = db(); assert risk.open_trades(con) == 0
    for s in ('NVDA', 'V', 'AMD', 'BRK.B'): positions.add(con, s, 'long', 1, 100, 90)
    assert risk.open_trades(con) == 4 and not risk.full(4) and '4 of 5' in risk.room(4)
    positions.add(con, 'KO', 'short', 1, 100, 110); assert risk.full(risk.open_trades(con))
    positions.closed(con, 'V', 101); assert risk.open_trades(con) == 4

def test_buy_message():
    con = db(); now = pd.Timestamp('2026-12-20'); x = dict(fam='F1', sym='AMD', signal='2026-12-18', status='pending', ref=500., dist=50., stop=450., due=None, why='x'); paper_r2.save(con, 'ftmo', [x], now)
    a, b = (paper_r2.messages(con, now, n)[0] for n in (4, 5))
    assert a[3] == 'UNPROVEN BUY: AMD' and '0.75% of the account, 1.50 shares' in a[4] and '4 of 5' in a[4]
    assert b[3] == 'UNPROVEN BUY: AMD (limit reached)' and 'LIMIT REACHED' in b[4] and b[3].startswith('UNPROVEN BUY')

def test_confirmed_alert_counts_open_trades():
    import inspect; s = inspect.getsource(monitor); assert s.count('riskmod.open_trades(con)') == 3 and 'my_trades.count(con))' not in s.replace('if not my_trades.count(con)', '')
