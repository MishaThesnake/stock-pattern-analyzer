import numpy as np, pandas as pd, pytest
import direction as D
from falcon import journal
from test_engine import fake

@pytest.fixture(scope='module')
def world(): return {s: fake(n=2600, seed=i, drift=.0004) for i, s in enumerate(('US500', 'XAUUSD'))}

def test_forecasts_do_not_use_the_future(world):
    cut = {s: d[:2200] for s, d in world.items()}; a, b = D.panel(world, 20), D.panel(cut, 20); a['q'], b['q'] = D.learned(a), D.learned(b)
    j = b.merge(a, on=['sym', 'date'], suffixes=('', '2')); assert len(j) == len(b) and j.q.notna().sum() > 300
    for k in D.FEATS + ['base', 'q']: np.testing.assert_allclose(j[k], j[k+'2'])

def test_forecast_is_logged_once_then_scored(world, tmp_path):
    c = journal.connect(tmp_path/'f.db'); early = {s: d[:2500] for s, d in world.items()}; day = early['US500'].index[-1]
    assert len(D.record(c, early, day)) == 4; D.record(c, early, day)
    assert c.execute('select count(*), count(up) from forecasts').fetchone()[:] == (4, 0)
    D.record(c, {s: d[:2506] for s, d in world.items()}, world['US500'].index[2505])
    r = c.execute('select up from forecasts where days=5 and sym=? and made_on=?', ('US500', str(day.date()))).fetchone()[0]
    x = world['US500'].close; assert r == int(x.iloc[2504] > x.iloc[2499]) and c.execute('select count(up) from forecasts where days=20').fetchone()[0] == 0
    assert 'too early' in D.scoreboard(c)[0]

def test_learns_a_planted_signal():
    r = np.random.default_rng(0); X = r.normal(size=(4000, 2)); y = (r.random(4000) < 1/(1+np.exp(-X[:, 0]))).astype(float); w = D.fit(X, y)
    assert .8 < w[1] < 1.2 and abs(w[2]) < .15
