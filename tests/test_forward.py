import sqlite3
import pandas as pd
import forward, paper_r2, my_trades
from falcon import journal
def con(): c = sqlite3.connect(':memory:'); c.row_factory = sqlite3.Row; c.executescript(journal.SCHEMA); paper_r2.ready(c); c.execute(my_trades.TABLE); return c
def test_counts_fills_and_misses():
    c = con(); add = lambda sym, st, e, R, late=0, book='ftmo', fam='F1': c.execute('insert into paper_r2(book,fam,sym,signal,late,status,entry,R) values(?,?,?,?,?,?,?,?)', (book, fam, sym, '2026-12-18', late, st, e, R))
    add('A', 'closed', 100, 1.); add('B', 'closed', 50, -1.); add('C', 'closed', 50, 5., late=1); add('D', 'pending', None, None); add('A', 'closed', 100, 9., book='all')
    c.execute("insert into signals(signal_date,sym,cls,strat,status) values('2026-12-18','X','stock','rsi2dip','not filled')"); c.execute("insert into my_trades(sym,fam,signal,entry,stop0,status) values('A','F1','2026-12-18',101,91,'open')")
    b = forward.board(c).set_index('id'); assert tuple(b.loc['T1', ['signals', 'waiting', 'closed', 'late']]) == (4, 1, 2, 1) and b.loc['T1', 'live_R'] == 0          # late trades and the comparison book do not count
    assert b.loc['A1', 'not_filled'] == 1
    f, missed = forward.fills(c); assert abs(f.worse_R.iloc[0] - .1) < 1e-9 and missed == 2
    assert 'week 2 of' in forward.report(c, pd.Timestamp('2027-01-01'))
def test_empty(): c = sqlite3.connect(':memory:'); assert forward.board(c).signals.sum() == 0 and 'none yet' in forward.report(c)
def test_review_needs_30_trades_and_12_weeks():
    c = con()
    for i in range(30): c.execute("insert into paper_r2(book,fam,sym,signal,late,status,entry,R) values('ftmo','F8',?,'2026-12-18',0,'closed',1,.1)", (f'S{i}',))
    assert 'Smooth' not in forward.report(c, pd.Timestamp('2027-01-20')).split('Review due')[1] and 'Smooth' in forward.report(c, pd.Timestamp('2027-04-20')).split('Review due')[1] and forward.board(c).set_index('id').loc['T4', 'inside']
