"""check_trades.py against cases whose answer is known beforehand."""
import numpy as np, pandas as pd, pytest
import check_trades as c

def trades(r, per_day=1): return pd.DataFrame(dict(date=np.repeat(pd.bdate_range('2010-01-01', periods=-(-len(r)//per_day)), per_day)[:len(r)], R=np.asarray(r, float)))
def coin(n, win, pay, seed=0): return np.where(np.random.default_rng(seed).random(n) < win, pay, -1.)

def test_no_edge_passes_as_often_as_theory_says():
    r = coin(4000, .5, 1.); r -= r.mean(); p, f = c.odds(trades(r), 1, daily=99, span=600)          # +10 before -10, then +5 before -10: 1/2 x 2/3
    assert abs(p - 1/3) < .04 and abs(p + f - 1) < .01

def test_luck_is_rare_with_an_edge_and_common_without():
    share = np.mean([c.luck(trades(coin(300, .5, 1., s)))['noedge'] < .05 for s in range(200)]); assert .01 < share < .11          # 5% by design
    assert np.mean([c.luck(trades(coin(300, .6, 1., s)))['noedge'] < .05 for s in range(60)]) > .85

def test_t_tail_matches_the_printed_tables():
    for t, df, p in ((1.812, 10, .05), (2.764, 10, .01), (6.314, 1, .05), (1.646, 1000, .05), (0, 5, .5)): assert abs(c.t_tail(t, df) - p) < 2e-4

def test_best_of_forty_coin_flippers_is_caught():
    hit = 0
    for s in range(200):
        X = np.random.default_rng(1000 + s).choice([-1., 1.], (40, 60)); hit += c.best_of(c.luck(trades(X[X.sum(1).argmax()]))['noedge'], 40) < .05
    assert hit/200 < .10          # an earlier version let 32% through

def test_limits_and_shrinking():
    t = trades([1.]*400); assert c.odds(t, 1) == (1., 0.) and c.odds(trades([-1.]*400), 1) == (0., 1.)
    assert c.odds(trades([-1., -1., 3.]*200, 3), 2.6, daily=5) [1] == 0          # the same day nets out: closed balance only, as the report says
    assert c.odds(trades(coin(600, .55, 1.)), 1, shrink=.5)[0] < c.odds(trades(coin(600, .55, 1.)), 1)[0]

def test_reads_money_and_refuses_bad_files(tmp_path):
    f = tmp_path/'t.csv'; d = pd.date_range('2024-01-01', periods=30).strftime('%Y-%m-%d')
    pd.DataFrame(dict(Close_Date=d, Profit=50, Risk=100)).to_csv(f, index=False); assert (c.load(f).R == .5).all()
    pd.DataFrame(dict(date=d, R=[None] + [1]*29)).to_csv(f, index=False); pytest.raises(ValueError, c.load, f)
    pd.DataFrame(dict(date=d[:5], R=1)).to_csv(f, index=False); pytest.raises(ValueError, c.load, f)
    pd.DataFrame(dict(day=d, R=1)).to_csv(f, index=False); pytest.raises(SystemExit, c.main, [str(f)])

def test_verdicts_and_examples():
    t = c.load('examples/lucky_coin_trades.csv'); assert 'PROMISING' in c.report(t) and 'EASILY BE LUCK' in c.report(t, tried=40)
    assert 'LOSES' in c.report(trades(coin(300, .4, 1.))) and c.streak([1, -1, -1, 1, -1]) == 2
    for f in ('market_dip_trades', 'lucky_coin_trades'): assert 'Prop challenge' in c.report(c.load(f'examples/{f}.csv'))

def test_missing_price_file_says_what_to_download(tmp_path, monkeypatch):
    from falcon import data
    monkeypatch.setattr(data, 'STOOQ', tmp_path/'a.zip'); monkeypatch.setattr(data, 'SAVED', tmp_path/'b.parquet'); pytest.raises(FileNotFoundError, data.stooq).match('stooq.com')
