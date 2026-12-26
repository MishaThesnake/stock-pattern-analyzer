import pandas as pd, pytest
from falcon import journal
import monitor, positions as p
def con(tmp_path): return journal.connect(tmp_path/'j.db')
def day(hi, lo, d='2026-12-28'): return pd.DataFrame(dict(high=[hi], low=[lo], close=[lo]), index=[pd.Timestamp(d)])

def test_short_and_long_levels(tmp_path):
    c = con(tmp_path); t = pd.Timestamp('2026-12-25'); p.add(c, 'KO', 'short', 5, 440, 453, 408, t); p.add(c, 'PEP', 'long', 20, 134, 135, None, t); U = lambda v, n: [(x[0].split('|')[2], x[1]) for x in p.update(c, t, {'KO': v, 'PEP': n})]
    assert U(day(450, 430), day(145, 138)) == [] and U(day(453.2, 440), day(145, 134.7)) == [('stop', 'KO'), ('stop', 'PEP')] and U(day(430, 407), day(145, 138)) == [('target', 'KO')] and U(day(460, 400), day(145, 138)) == [('both', 'KO')]
    assert '-65.00' in p.report(c) and '-45.00' in p.report(c)

def test_bars_before_it_was_recorded_do_not_count(tmp_path):
    c = con(tmp_path); p.add(c, 'KO', 'short', 8, 440, 453, now=pd.Timestamp('2026-12-25')); assert p.update(c, None, {'KO': day(500, 400, '2026-12-23')}) == []

def test_closed_and_bad_input(tmp_path):
    c = con(tmp_path); p.add(c, 'KO', 'short', 8, 440, 453); pytest.raises(SystemExit, p.add, c, 'KO', 'long', 1, 1, 1); pytest.raises(SystemExit, p.add, c, 'X', 'long', 1, 10, 9, 8); p.closed(c, 'KO', 430); assert p.report(c) == 'No open positions.'

def test_monitor_sends_each_touch_once_and_a_fault_stays_inside(tmp_path, monkeypatch):
    c = con(tmp_path); p.add(c, 'KO', 'short', 8, 440, 453, now=pd.Timestamp('2026-12-25')); monkeypatch.setattr(monitor, 'log', lambda t: None); monkeypatch.setattr(monitor.data, 'stocks', lambda: {'KO': day(454, 440)}); monkeypatch.setattr(p, 'quotes', lambda s: {}); now = pd.Timestamp('2026-12-28 22:00')
    for f in 'ab': monitor.own(c, dict(stock_file=f), now)
    assert [r['title'] for r in c.execute('select title from alerts')] == ['STOP TOUCHED: KO']
    monkeypatch.setattr(p, 'update', lambda *a: 1/0); st = dict(stock_file='c'); monitor.own(c, st, now); assert st['own_error'] == 'ZeroDivisionError'
