import numpy as np, pandas as pd
import stocks17y
from falcon.engine import Book, run, signals
from falcon.strategies import features
from test_engine import fake

def book():
    b = Book('A', 'stock', features(fake(seed=3, drift=.002), 'stock')); b.f['anyday'] = b.f.ma200.notna(); return {'A': b}

def test_random_baseline_matches_signal_count_and_pool():
    b = book(); n = int(b['A'].f.trend.sum()); s = stocks17y.rand_sig(b, 'trend', 'anyday', np.random.default_rng(1)); rows = [x[3] for v in s.values() for x in v]
    assert n and len(rows) == n == len(set(rows)) and b['A'].f.anyday.to_numpy()[rows].all()

def test_month_bootstrap_brackets_the_mean():
    b = book(); f = b['A'].f; _, t = run(b, signals(b, {'stock': ('trend', 'kote')}), f.index[0], f.index[-1]); lo, hi = stocks17y.ci(t)
    assert lo < t.R.mean() < hi

def test_splice_keeps_history_scales_new_bars_and_skips_weekends():
    from falcon.data import splice
    i = pd.date_range('2026-12-07', '2026-12-23'); new = pd.DataFrame({k: np.arange(10., 10+len(i)) for k in ('open', 'high', 'low', 'close', 'volume')}, i)
    old = new[:'2026-12-18'].copy(); old = old[old.index.dayofweek < 5]; old[['open', 'high', 'low', 'close']] *= 41; s = splice(old, new)
    pd.testing.assert_frame_equal(s[:len(old)], old, check_freq=False)
    assert [d.day for d in s.index[len(old):]] == [21, 22, 23] and np.allclose(s.close[len(old):], 41*new.close['2026-12-21':])
    assert splice(old, new['2026-12-20':]) is old       # no shared days: refuse to guess a scale

def test_half_finished_us_bar_is_dropped():
    from falcon.data import complete
    d = pd.DataFrame({'close': [1., 2.]}, pd.to_datetime(['2026-12-17', '2026-12-18']))
    assert len(complete(d, pd.Timestamp('2026-12-18T20:11Z'))) == 1 and len(complete(d, pd.Timestamp('2026-12-18T22:01Z'))) == 2
