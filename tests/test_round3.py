"""Round 3 simulator: the same as round 2 for buys, mirrored for shorts. Needs the lab environment."""
import sys; sys.path[:0] = ['research/round3', 'research/round2', '.']
import numpy as np, pandas as pd, pytest
pytest.importorskip('numba')
import lib, lib3
from test_round2 import world
def data(): W = world(); F = lib.feats(W, 'stock'); p = [np.ascontiguousarray(F[k].to_numpy(float)) for k in ('open', 'high', 'low', 'close', 'atr')]; r = np.random.default_rng(1); s = np.where(r.random(p[0].shape) < .02, r.random(p[0].shape), np.nan); return p, F['ma50'].to_numpy(float).copy(), s, np.arange(len(p[0]))
@pytest.mark.parametrize('hold,ma', [(10, False), (10**6, True), (25, True)])
def test_buys_equal_round_2(hold, ma):
    p, x, s, day = data(); x = x if ma else np.full_like(x, np.nan); a = lib.sim(*p, x, s, day, 60, 890, 2., hold, 0., 3, 8, .0007, .0002); b = lib3.sim3(*p, x, s, day, 60, 890, 2., hold, 3, 8, .0007, .0002, 1); assert len(a) > 50; np.testing.assert_allclose(sorted(a), sorted(b))
def test_shorts_are_the_mirror_image():
    p, x, s, day = data(); m = 1000.; off = np.full_like(x, np.nan); O, H, L, C, A = p; s = np.where(O < 300, s, np.nan); a = lib3.sim3(m - O, m - L, m - H, m - C, A, off, s, day, 60, 890, .3, 10, 3, 8, 0., 0., 1); b = lib3.sim3(O, H, L, C, A, off, s, day, 60, 890, .3, 10, 3, 8, 0., 0., -1)
    k = lambda t: {(q[0], q[2]): (q[1], q[3]) for q in t}; a, b = k(a), k(b); same = [i for i in a if i in b]; assert len(same) > 30
def test_short_by_hand():
    f = lambda v: np.array(v, float).reshape(-1, 1); n = np.nan; t = lib3.sim3(f([100, 100, 95, 90]), f([101, 101, 96, 112]), f([99, 94, 89, 88]), f([100, 95, 90, 111]), f([5]*4), f([n]*4), f([1, n, n, n]), np.arange(4), 0, 2, 2., 99, 3, 8, 0., 0., -1); assert len(t) == 1 and t[0][0] == 1 and t[0][1] == 3 and t[0][3] == pytest.approx(-1.)      # short at 100, stop 110, hit on the last day
import run3
def fake_earnings(i, names):
    r = np.random.default_rng(3); rows = []
    for j, s in enumerate(names):
        for t in range(20 + j, len(i), 63): rows.append(dict(ticker=s, first_tradeable_session=i[t], announced_at=i[t].tz_localize('UTC'), statement_accepted_at=(i[t] + pd.Timedelta(days=3, hours=20)).tz_localize('UTC'), revenue_yoy_change=r.random(), eps_yoy_change=r.random()*2, sue=r.normal(1, 2)))
    return pd.DataFrame(rows)
def frames(W, d, upto=None):
    F = run3.more(lib.feats(W, 'stock')); return F | run3.earnings(F, d if upto is None else d[d.announced_at <= upto.tz_localize('UTC')])
def lively(seed, drift):
    """Made-up market: common moves, falls, rallies, and reports that gap the price."""
    r = np.random.default_rng(seed); n, m = 900, 12; i = pd.bdate_range('2015-01-01', periods=n); names = [f'S{k}' for k in range(m)]; d = fake_earnings(i, names); gap = np.zeros((n, m)); k = i.get_indexer(d.first_tradeable_session); gap[k, d.ticker.str[1:].astype(int)] = np.where(d.sue > 1, .07, 0.)
    wave = drift*np.sign(np.sin(np.arange(n)/60))[:, None]; step = r.normal(0, .012, (n, m)) + r.normal(0, .009, (n, 1)) + wave - .07*(r.random((n, m)) < .01); c = np.exp(np.cumsum(step + gap, 0) + 4); o = np.vstack([c[:1], c[:-1]])*np.exp(gap*.9 + r.normal(0, .004, (n, m))); hi, lo = np.maximum(o, c)*1.004, np.minimum(o, c)*.996; f = lambda x: pd.DataFrame(x, i, names); C = f(c)
    return dict(open=f(o), high=f(hi), low=f(lo), close=C, volume=f(r.lognormal(10, .4, (n, m))), elig=C > 0, mkt=C.pct_change().mean(axis=1).fillna(0).add(1).cumprod()), d
@pytest.mark.parametrize('fam', list(run3.GRID))
def test_future_bars_and_reports_never_change_a_signal(fam):
    n = 0
    for seed, drift in ((1, .003), (2, .004), (3, .0015)):
        W, d = lively(seed, drift); i = W['close'].index; a = frames(W, d)
        for cut in (500, 640, 777):
            b = frames({k: v.iloc[:cut] for k, v in W.items()}, d, i[cut-1])
            for g in run3.GRID[fam]: x, _ = run3.rule(a, fam, g); y, _ = run3.rule(b, fam, g); pd.testing.assert_frame_equal(x.iloc[:cut], y, check_freq=False); n += int(y.notna().sum().sum())
    assert n > 0
