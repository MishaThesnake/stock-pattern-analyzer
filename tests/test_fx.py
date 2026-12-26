import numpy as np, pandas as pd, pytest
from falcon import fx

def hours(n=24*1400, seed=1):
    r = np.random.default_rng(seed); i = pd.date_range('2018-01-01', periods=n, freq='h', tz='UTC'); c = 100*np.exp(np.cumsum(r.normal(0, .002, n))); o = np.r_[c[0], c[:-1]]
    d = pd.DataFrame(dict(open=o, high=np.maximum(o, c)*(1 + r.uniform(0, .001, n)), low=np.minimum(o, c)*(1 - r.uniform(0, .001, n)), close=c), i); t = i.tz_convert('America/New_York') + pd.Timedelta(hours=7); return d[t.dayofweek < 5]

H = hours()
@pytest.mark.parametrize('tf', ['4H', 'D'])
@pytest.mark.parametrize('short', [False, True])
def test_orders_do_not_change_when_the_future_is_removed(tf, short):
    cut = pd.Timestamp('2021-03-10 22:00', tz='UTC'); full, part = fx.Frame(H, tf, short), fx.Frame(H[H.index < cut], tf, short); n = len(part.c) - 1; seen = 0
    for st, rule in fx.RULES.items():
        if tf not in fx.TFS[st]: continue
        A, B = rule(full), rule(part); assert A.keys() == B.keys()
        for k in A:
            a, b = A[k]['t'] < n, B[k]['t'] < n; seen += a.sum()
            for c in ('t', 'stop', 'price', 'tgt'):
                if A[k][c] is not None: np.testing.assert_allclose(A[k][c][a].astype(float), B[k][c][b].astype(float), err_msg=str(k))
    assert seen > 500

def test_daily_bar_ends_at_five_pm_new_york():
    d = fx.bars(H, 'D'); t = H.index.tz_convert('America/New_York'); day = H[(t >= pd.Timestamp('2019-06-04 17:00', tz='America/New_York')) & (t < pd.Timestamp('2019-06-05 17:00', tz='America/New_York'))]
    x = d.loc['2019-06-06']; assert (x.high, x.low, x.close) == (day.high.max(), day.low.min(), day.close.iloc[-1])

def frame(rows, a=1.):
    f = fx.Frame.__new__(fx.Frame); x = np.array(rows, float); f.o, f.h, f.l, f.c = x.T; n = len(x); f.A = np.full(n, a); f.days = np.arange(n, dtype=float); f.trail = np.full(n, np.nan); f.tf = 'D'; return f
Z = [(100, 100.5, 99.5, 100)]*260
def one(after, how='2R', kind='open', price=None, stop=98., side=0., swap=0., tgt=None, dyn=None):
    f = frame(Z + after + [(100, 100.5, 99.5, 100)]*3); q = dict(t=np.array([260]), kind=kind, price=None if price is None else np.array([price]), stop=np.array([stop]), tgt=None if tgt is None else np.array([tgt]), life=3, dyn=dyn); return fx.trades(f, q, how, dict(side=side, swap=swap))
S = (100, 100.5, 99.5, 100)
def test_stop_first_when_both_hit(): assert one([S, (100, 105, 97, 100)])[0][2] == pytest.approx(-1)
def test_target(): assert one([S, (100, 105, 99, 104)])[0][2] == pytest.approx(2)
def test_gap_through_stop_fills_at_open(): assert one([S, (100, 101, 99, 100), (95, 96, 94, 95)])[0][2] == pytest.approx(-2.5)
def test_limit_not_touched_is_missed(): f = frame(Z + [S] + [(101, 102, 100.8, 101)]*9); assert fx.trades(f, dict(t=np.array([260]), kind='limit', price=np.array([99.]), stop=np.array([98.]), tgt=None, life=3, dyn=None), '2R', dict(side=0, swap=0)) == []
def test_limit_entry_bar_high_is_not_a_target(): x = one([S, (101, 110, 99, 100), (100, 101, 97, 98)], kind='limit', price=100.); assert x[0][2] == pytest.approx(-1)
def test_costs_and_swap(): x = one([S, (100, 101, 99, 100), (100, 105, 99, 104)], side=.1, swap=.05)[0]; assert x[3] == pytest.approx(((100 + 104)*.001 + 100*.0005)/2) and x[2] == pytest.approx(2 - x[3])
def test_swing_needs_bars_on_both_sides():
    d = pd.DataFrame(dict(high=[1, 2, 5, 3, 2, 1.], low=[0, 1, 4, 2, 1, 0.])); s = fx.swings(d, 2); assert s.h1.isna()[:4].all() and s.h1[4] == 5
def test_shorts_mirror_longs():
    d = fx.bars(H, 'D'); m = fx.mirror(fx.mirror(d)); pd.testing.assert_frame_equal(m, d); assert (fx.mirror(d).high >= fx.mirror(d).low).all()
