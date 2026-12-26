import numpy as np, pandas as pd, pytest
from test_engine import fake
from falcon import journal
from falcon.engine import Book, run, signals
from falcon.grades import grade
from falcon.strategies import features
from weekly import compare

def test_journal_replay_matches_backtest():
    d = fake(seed=3, drift=.002); b = {'A': Book('A', 'stock', features(d, 'stock'))}; n = 0
    for st in ('trend', 'kote'):
        for x in run(b, signals(b, {'stock': (st,)}), d.index[0], d.index[-1])[1].itertuples():
            r = journal.follow(b['A'], st, d.index[d.index.get_loc(x.entry_date)-1]); assert r['status'] == 'closed' and r['R'] == pytest.approx(x.R); n += 1
    assert n > 3

def test_journal_no_duplicate_while_open(tmp_path):
    c = journal.connect(tmp_path/'j.db'); s = dict(signal_date='2026-01-01', sym='A', cls='stock', strat='trend', grade='A', plan_entry=1., plan_stop=.9)
    assert journal.log(c, s) and not journal.log(c, s | dict(signal_date='2026-01-02'))

def test_drift_flags():
    back = np.r_[np.full(400, -1.), np.full(600, 1.)]
    assert 'too few' in compare(np.ones(5), back)['verdict'] and 'worse' in compare(-np.ones(30), back)['verdict'] and compare(np.r_[-np.ones(12), np.ones(18)][np.random.default_rng(1).permutation(30)], back)['verdict'] == 'in line'

def test_grades(): assert [grade(.5, .1, 1, 1), grade(.2, .05, -1, 1), grade(.05, .01, 1, 1), grade(.05, .1, 1, 1), grade(-.05, .1, 1, 1), grade(-.5, .1, 1, 1)] == ['A+', 'A', 'B', 'C', 'D', 'F']

def test_only_reviewed_setups_are_scanned():
    from falcon.build import LIVE
    assert LIVE == {'stock': ('rsi2dip',), 'metal': ('trend',), 'crypto': ('trend',)}

def test_dropped_connection_falls_back_to_saved_prices(monkeypatch, tmp_path):
    import requests
    from falcon import data
    monkeypatch.setattr(data, 'CACHE', tmp_path); monkeypatch.setattr(data.time, 'sleep', lambda s: None); monkeypatch.setattr(data, 'ftmo', lambda: [{'symbol': 'BTCUSD', 'class': 'Crypto'}, {'symbol': 'ETHUSD', 'class': 'Crypto'}])
    fake(n=400).to_csv(tmp_path/'BTCUSDT.csv'); n = []
    def down(*a, **k): n.append(1); raise requests.exceptions.SSLError('EOF')
    monkeypatch.setattr(data.requests, 'get', down); bad = []; out = data.crypto(True, bad)
    assert list(out) == ['BTCUSD'] and sorted(bad) == ['BTCUSD', 'ETHUSD'] and len(n) == 6
