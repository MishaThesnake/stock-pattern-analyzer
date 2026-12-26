"""The lab on made-up results: 48 worthless rules must rarely pass; a rule with a real edge must be found."""
import sys; sys.path.insert(0, 'research/lab')
import numpy as np, pandas as pd, pytest
pytest.importorskip('scipy')
import stats as S

def grid(rng, edge=0., n=48, T=1040, rho=.6):
    """Weekly R of n related rules: shared part (rho) plus own part, fat tails."""
    f = rng.standard_t(4, T)/np.sqrt(2); own = rng.standard_t(4, (T, n))/np.sqrt(2); return pd.DataFrame(np.sqrt(rho)*f[:, None] + np.sqrt(1 - rho)*own + edge)

def test_worthless_rules_rarely_pass():
    r = np.random.default_rng(1); X = [grid(r) for _ in range(60)]; p = np.array([S.spa(x, B=400)[1] for x in X]); d = np.array([S.dsr(x.to_numpy()[:, np.argmax(S.sharpe(x))], S.sharpe(x), 48)[0] for x in X]); q = np.array([S.pbo(x, 10)['pbo'] for x in X[:20]])
    assert (p < .05).mean() <= .12 and (d > .95).mean() <= .12 and .25 < q.mean() < .75

def test_naive_test_would_have_passed_them():
    r = np.random.default_rng(2); best = [S.psr(x.to_numpy()[:, np.argmax(S.sharpe(x))]) for x in (grid(r) for _ in range(40))]; assert np.mean(np.array(best) > .95) > .4

def test_real_edge_is_found():
    r = np.random.default_rng(3); x = grid(r); x[7] += .25; assert S.spa(x)[1] < .01 and S.pbo(x, 12)['pbo'] < .05 and S.dsr(x[7], S.sharpe(x), 48)[0] > .95 and (S.cpcv(x) > 0).all() and S.min_weeks(x[7]) < 200

def test_walk_forward_never_sees_the_future():
    w = pd.period_range('2005-01-03', '2014-12-28', freq='W'); M = pd.DataFrame(0., w, ['a', 'b']); n = len(w); M['a'] = np.where(w.year < 2012, .1, -1) + np.tile([.01, -.01], n)[:n]; M['b'] = np.where(w.year < 2012, -.1, 1) + np.tile([.01, -.01], n)[:n]
    t = pd.DataFrame([(d.start_time, d.end_time, c, M.at[d, c]) for d in w for c in 'ab'], columns=['entry_date', 'exit_date', 'cfg', 'R']); _, k = S.walk(M, t, 3, False); assert k[2012] == 'a' and k[2014] == 'b'
