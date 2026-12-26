"""Champion rules and S0: no look-ahead, every switch does something, exits follow the written order. Needs the lab environment (numba)."""
import sys; sys.path[:0] = ['research/lab', 'research/champions']
import numpy as np, pandas as pd, pytest
pytest.importorskip('numba')
import rules as X, s0

def stock(seed=0, n=900):
    """A fast, trending made-up stock."""
    r = np.random.default_rng(seed); c = 20*np.exp(np.cumsum(r.normal(.004, .045, n))); o = c*np.exp(r.normal(0, .02, n)); w = np.abs(r.normal(0, .025, (2, n))); return pd.DataFrame(dict(open=o, high=np.maximum(o, c)*(1 + w[0]), low=np.minimum(o, c)*(1 - w[1]), close=c, volume=r.lognormal(17.5, .6, n)), pd.bdate_range('2015-01-01', periods=n))

def sigs(name, d): on = pd.Series(True, d.index); return {c: (np.asarray(pd.Series(k['sig']).eq(True)), np.asarray(k['stop'], float)) for c, k in X.orders(name, X.prep(d, name == 'SHORT'), on, pd.Series(.95, d.index))}

@pytest.mark.parametrize('name', list(X.GRIDS))
def test_signals_do_not_use_the_future(name):
    for seed in range(3):
        d = stock(seed); A, B = sigs(name, d), sigs(name, d.iloc[:600])
        for c in A: assert (A[c][0][:600] == B[c][0]).all(); i = np.flatnonzero(B[c][0]); assert np.allclose(A[c][1][i], B[c][1][i])

def test_vwap_switch_removes_trades():
    a = b = 0
    for seed in range(40): s = sigs('LUK', stock(seed)); a += s[9, 9, 1][0].sum(); b += s[9, 9, 0][0].sum(); assert not (s[9, 9, 1][0] & ~s[9, 9, 0][0]).any()
    assert 0 < a < b

def test_stop_counts_before_target_and_gaps_fill_at_the_open():
    z = lambda *a: np.array(a, float); n = 4; sig = np.array([1, 0, 0, 0], bool); run = lambda o, h, l, c: X.sim(z(*o), z(*h), z(*l), z(*c), sig, 0, 1, np.full(n, np.inf), np.full(n, 90.), np.zeros(n), np.ones(n), np.full(n, -np.inf), 3., 0., 0, .5, np.full(n, np.inf), False, 99)[0]
    assert run((100, 100, 100, 100), (101, 140, 101, 101), (99, 89, 99, 99), (100, 100, 100, 100))[5] == 90
    assert run((100, 100, 80, 100), (101, 101, 81, 101), (99, 99, 79, 99), (100, 100, 80, 100))[5] == 80

def test_s0_signals_do_not_use_the_future():
    r = np.random.default_rng(0); n = 4000; c = 100*np.exp(np.cumsum(r.normal(0, .001, n))); o = np.r_[100, c[:-1]]; w = np.abs(r.normal(0, .0005, (2, n))); d = pd.DataFrame(dict(open=o, high=np.maximum(o, c)*(1 + w[0]), low=np.minimum(o, c)*(1 - w[1]), close=c), pd.date_range('2020-01-06 01:00', periods=n, freq='h'))
    for cut in (2503, 3001): A, B = s0.signals(d)[0], s0.signals(d.iloc[:cut])[0]; assert all((A[k][0][:cut] == B[k][0]).all() for k in A)
