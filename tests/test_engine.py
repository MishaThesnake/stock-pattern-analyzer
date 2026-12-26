import numpy as np, pandas as pd, pytest
from falcon.engine import Book, Position, run, signals
from falcon.strategies import features, letter, rs_rank

def fake(n=700, seed=0, drift=.001):
    r = np.random.default_rng(seed); c = 100*np.exp(np.cumsum(r.normal(drift, .02, n))); o = c*np.exp(r.normal(0, .005, n))
    i = pd.date_range('2020-01-01', periods=n, freq='B')
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c)*1.008, low=np.minimum(o, c)*.992, close=c, volume=r.uniform(1, 3, n)), i)

def bar(o, h, l, c, ma=0): return dict(open=o, high=h, low=l, close=c, ma5=ma, ma10=ma, ma25=ma, ma50=ma, atr=1)
D = pd.date_range('2024-01-01', periods=30)

@pytest.mark.parametrize('k', [430, 555, 640])
def test_no_lookahead_in_features(k):
    raw = {s: fake(seed=s) for s in range(6)}; cl = pd.DataFrame({s: d.close for s, d in raw.items()})
    full = features(raw[0], 'stock', rs_rank(cl)[0]); cut = features(raw[0][:k], 'stock', rs_rank(cl[:k])[0])
    pd.testing.assert_frame_equal(full[:k], cut)

def test_future_bars_do_not_change_past_equity():
    d = fake(seed=3, drift=.002); start = d.index[0]; st = {'stock': ('trend', 'kote')}
    e2 = d.copy(); e2.iloc[600:, :4] *= .5
    def go(x): b = {'A': Book('A', 'stock', features(x, 'stock'))}; return run(b, signals(b, st), start, d.index[-1])[0].equity[:600]
    assert go(d).nunique() > 10; pd.testing.assert_series_equal(go(d), go(e2))

def test_entry_is_next_open_and_stop_ignores_entry_bar_low():
    d = fake(seed=3, drift=.002); b = {'A': Book('A', 'stock', features(d, 'stock'))}; s = signals(b, {'stock': ('trend',)})
    _, t = run(b, s, d.index[0], d.index[-1]); f = b['A'].f; assert len(t)
    for x in t.itertuples():
        i = f.index.get_loc(x.entry_date); assert f.trend.iloc[i-1] and x.entry == f.open.iloc[i]
        assert x.entry - x.stop0 == pytest.approx(min(.08*x.entry, 2*f.atr.iloc[i-1]))

def test_gap_through_stop_fills_at_open():
    p = Position('A', 'index', 'trend', D[0], 100, 95); p.step(D[1], bar(90, 91, 89, 90)); assert p.exit == 90 and p.R < -2

def test_stop_beats_target_on_same_bar():
    p = Position('A', 'index', 'trend', D[0], 100, 95); p.step(D[1], bar(100, 120, 94, 118)); assert p.why == 'stop' and -1.1 < p.R < -1

def test_half_at_3r_then_breakeven():
    p = Position('A', 'index', 'trend', D[0], 100, 95, mult=0); p.step(D[1], bar(101, 116, 100.5, 114)); assert p.half and p.stop == 100
    p.step(D[2], bar(104, 105, 99, 100)); assert p.why == 'breakeven' and p.R == pytest.approx(1.5)

def test_limit_bar_high_gives_no_credit():
    p = Position('A', 'stock', 'trend', D[0], 100, 95); p.step(D[0], bar(120, 121, 99, 100), True, True); assert not p.half and p.stop == 95

def test_costs_by_hand():
    p = Position('A', 'crypto', 'kote', D[0], 100, 90); p.step(D[10], bar(100, 101, 99, 100)); p.leave = 'x'; p.step(D[10], bar(100, 101, 99, 100))
    assert p.cash == pytest.approx(-(2*100*.00115 + 100*.30/365*10))

def test_letters(): assert [letter(x) for x in (95, 85, 75, 65, 55, 10)] == ['A+', 'A', 'B', 'C', 'D', 'F']

from falcon import velotrade
@pytest.mark.parametrize('k', [300, 455, 640])
def test_velotrade_signals_have_no_lookahead(k):
    d = fake(seed=4); full = velotrade.add(features(d, 'stock')); cut = velotrade.add(features(d[:k], 'stock'))
    pd.testing.assert_frame_equal(full[:k], cut)

def test_every_velotrade_setup_fires_and_exits_make_sense():
    n = dict.fromkeys(velotrade.NAMES, 0)
    for s in range(12):
        d = fake(seed=s, drift=.0005); b = {'A': Book('A', 'stock', velotrade.add(features(d, 'stock')))}
        for x in n:
            _, t = run(b, signals(b, {'stock': ('v_'+x,)}), d.index[0], d.index[-1]); n[x] += len(t)
            assert (t[t.why == 'target'].exit > t[t.why == 'target'].entry).all() and (t.stop0 < t.entry).all()
    assert min(n.values()) > 0, n
