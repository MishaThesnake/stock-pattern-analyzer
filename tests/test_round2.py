"""Round 2 bench: no look-ahead and exits as written. Needs the lab environment (numba)."""
import sys; sys.path[:0] = ['research/round2', '.']
import numpy as np, pandas as pd, pytest
pytest.importorskip('numba')
import lib, run
def world(n=900, m=12, seed=0):
    r = np.random.default_rng(seed); i = pd.bdate_range('2015-01-01', periods=n); c = pd.DataFrame(50*np.exp(np.cumsum(r.normal(-.002, .02, (n, m)) + .14*(r.random((n, m)) < .02), 0)), i, [f'S{k}' for k in range(m)]); o = c.shift().fillna(50)*np.exp(r.normal(0, .025, (n, m))); hi = np.maximum(o, c)*(1 + r.random((n, m))*.01); lo = np.minimum(o, c)*(1 - r.random((n, m))*.01)
    return dict(open=o, high=hi, low=lo, close=c, volume=pd.DataFrame(r.lognormal(10, 1., (n, m)), i, c.columns), elig=c > 0, mkt=c.pct_change().mean(axis=1).fillna(0).add(1).cumprod())
@pytest.mark.parametrize('fam', list(run.GRID))
def test_future_bars_never_change_a_signal(fam):
    W = world(); cut = 700; V = {k: v.iloc[:cut] for k, v in W.items()}; n = 0
    for g in (run.GRID[fam][0], run.GRID[fam][-1]): a, _ = run.rule(lib.feats(W, 'stock'), fam, g); b, _ = run.rule(lib.feats(V, 'stock'), fam, g); pd.testing.assert_frame_equal(a.iloc[:cut], b); n += int(a.notna().sum().sum())
    assert n > 0
def bench(O, H, L, C, A, S, **k):
    f = lambda x: np.array(x, float).reshape(-1, 1); d = dict(k=1., hold=99, trail=0.) | k
    return lib.sim(f(O), f(H), f(L), f(C), f(A), np.full((len(O), 1), np.nan), f(S), np.arange(len(O)), 0, len(O) - 2, d['k'], d['hold'], d['trail'], 3, 8, 0., 0.)
N = np.nan
def test_entry_next_open_and_gap_fills_at_the_open():
    t = bench([10, 100, 80, 80], [10, 101, 81, 81], [10, 99, 79, 79], [10, 100, 80, 80], [10]*4, [1, N, N, N]); assert len(t) == 1 and t[0][0] == 1 and t[0][3] == pytest.approx(-2.)
def test_hold_exit_is_the_open_after_n_bars():
    t = bench([10, 100, 100, 110, 130], [10, 101, 101, 111, 131], [10, 99, 99, 109, 129], [10, 100, 100, 110, 130], [10]*5, [1, N, N, N, N], hold=2); assert t[0][1] == 3 and t[0][3] == pytest.approx(1.)
def test_trail_uses_the_previous_close_only():
    t = bench([10, 100, 120, 118, 118], [10, 101, 141, 119, 119], [10, 99, 112, 110, 117], [10, 100, 140, 118, 118], [10]*5, [1, N, N, N, N], trail=2.); assert t[0][1] == 3 and t[0][3] == pytest.approx(1.8)      # stop 140 - 20 = 120 applies from the next bar, which opens below it at 118
def test_a_slot_freed_by_an_intraday_stop_is_not_used_that_morning():
    f = lambda *x: np.column_stack([np.array(v, float) for v in x]); n = 5
    O = f([10, 100, 100, 100, 100], [10, 50, 50, 50, 50]); H = O + 1; L_ = O - 1; L_[2, 0] = 80; C = O.copy(); A = np.full((n, 2), 10.); S = np.full((n, 2), np.nan); S[0, 0] = 1; S[1, 1] = 1
    t = lib.sim(O, H, L_, C, A, np.full((n, 2), np.nan), S, np.arange(n), 0, n - 2, 1., 99, 0., 3, 1, 0., 0.); assert [x[2] for x in t] == [0]      # one slot: name 0 is stopped on day 2, so name 1 cannot enter at that day's open
