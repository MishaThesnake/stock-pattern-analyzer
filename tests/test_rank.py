import pandas as pd
import rank
from falcon.strategies import features
from test_engine import fake

def test_full_pass_is_exactly_the_live_signal():
    n = 0
    for cls in ('metal', 'crypto'):
        for seed in range(4): f = features(fake(seed=seed, drift=.002), cls); r = rank.rules('trend', f, cls); a = r.all(axis=1); assert (a == f.trend[r.index]).all(); n += a.sum()
    d = fake(seed=3, drift=.002); f = features(d, 'stock', pd.Series(.9, d.index)); r = rank.rules('rsi2dip', f, 'stock'); assert (r.all(axis=1) == f.rsi2dip[r.index]).all(); assert n > 30

def test_losing_grades_get_no_entry(monkeypatch, tmp_path):
    from falcon.engine import Book
    d = fake(seed=1, drift=.002); d.index = pd.date_range(end=pd.Timestamp.now('UTC').tz_localize(None).normalize(), periods=len(d)); b = {'XAUUSD': Book('XAUUSD', 'metal', features(d, 'metal'))}
    for g, has in (('F', False), ('C', True)):
        p = tmp_path/'t.csv'; pd.DataFrame([dict(market='metal', passed=k, grade=g, win=20., avgR=-.1, trades=50) for k in range(7)]).to_csv(p, index=False); monkeypatch.setattr(rank, 'TABLE', p)
        assert rank.ranked('metal', b)[0].entry.notna().all() == has

def test_crypto_grade_comes_from_the_hindsight_free_test():
    from falcon.grades import table
    assert table()['trend', 'crypto']['grade'] == 'C' and table()['trend', 'metal']['grade'] == 'A+'
