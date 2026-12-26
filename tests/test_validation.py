"""The validation engine: fills, costs, places, no look-ahead. Needs the lab environment (numba)."""
import sys; sys.path[:0] = ['research/validation', '.']
import numpy as np, pandas as pd, pytest
pytest.importorskip('numba')
import engine as E, signals as X
def bars(rows): a = np.array(rows, float); return dict(o=a[:, 0], h=a[:, 1], l=a[:, 2], c=a[:, 3], a=np.full(len(a), 5.), day=np.arange(len(a)))
def go(rows, at=(0,), **p): b = bars(rows); return E.run(b, np.array(at), sdist=np.full(len(rows), 10.), **p), b
def test_enters_next_open_and_gap_through_stop_fills_at_the_open():
    z, _ = go([(100, 101, 99, 100), (102, 103, 101, 102), (85, 86, 84, 85)]); assert z[0, 1] == 1 and z[0, 3] == 102 and z[0, 5] == 85
def test_stop_wins_when_stop_and_target_share_a_bar():
    z, _ = go([(100, 101, 99, 100), (100, 125, 85, 110)], tabs=np.full(2, 120.)); assert z[0, 5] == 90
def test_limit_needs_the_price_and_strict_needs_more():
    r = [(100, 101, 99, 100), (100, 101, 97, 98), (98, 99, 97, 98)]; f = lambda v, **k: len(go(r, lim=np.full(3, v), **k)[0]); assert (f(97.5), f(96.), f(97.), f(97., strict=False)) == (1, 0, 0, 1)          # by default a touch is not a fill
def test_close_rule_sells_at_the_next_open():
    z, _ = go([(100, 101, 99, 100), (100, 101, 99, 100), (100, 108, 99, 107), (109, 110, 108, 109)], X=np.full(4, 105.)); assert z[0, 2] == 3 and z[0, 5] == 109
def test_costs_and_nights_lower_R():
    z, b = go([(100, 101, 99, 100)] + [(100, 101, 99, 100)]*5, hold=3); R, c = E.price_R(z, b['day'], 'stock'); nights = z[0, 2] - z[0, 1]; assert c[0] == pytest.approx(.0007*200/10) and R[0] == pytest.approx(-c[0] - .00022*100*nights/10)
def test_places_are_limited_and_reused_only_the_day_after():
    assert E.pick(np.array([0, 0, 5, 6]), np.array([5, 3, 9, 9]), 1, 99).tolist() == [True, False, False, True]
def test_daily_marks_add_up_to_the_trade():
    ix = pd.bdate_range('2024-01-01', periods=6); C = pd.DataFrame({'A': [100, 101, 99, 104, 106, 107.]}, ix); t = pd.DataFrame(dict(entry_date=[ix[1]], exit_date=[ix[4]], sym='A', d=1, e=100., r=10., R=.55, cost=.02)); assert E.daily(t, C, .01).sum() == pytest.approx(.0055)
def frame(n=900, seed=1):
    g = np.random.default_rng(seed); i = pd.bdate_range('2015-01-01', periods=n); c = 50*np.exp(np.cumsum(g.normal(.0006, .02, n))); o = c*np.exp(g.normal(0, .005, n)); d = pd.DataFrame(dict(open=o, high=np.maximum(o, c)*(1 + g.random(n)*.01), low=np.minimum(o, c)*(1 - g.random(n)*.01), close=c, volume=g.lognormal(10, 1, n)), i); d['rs'] = .95; d['atr'] = X.atr(d)
    for k in (50, 150, 200): d[f'm{k}'] = d.close.rolling(k).mean()
    return d
@pytest.mark.parametrize('st', list(X.GRID))
def test_future_bars_never_change_a_signal(st):
    n = 0
    for seed in range(8):
        d = frame(seed=seed); g = tuple(v[0] for v in X.GRID[st]); a, _ = X.orders(st, d, 'stock', d.rs, g); b, _ = X.orders(st, d.iloc[:700], 'stock', d.rs.iloc[:700], g); assert (a[:700] == b).all(); n += a.sum()
    assert n or st in ('B3', 'B5')
