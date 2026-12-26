import numpy as np, pandas as pd
import survey
from test_engine import fake

def test_signals_never_use_later_bars():
    d = fake(seed=2, n=900, drift=.001); full = survey.setups(d)
    for cut in (500, 640, 777):
        part = survey.setups(d.iloc[:cut])
        for k in full:
            if 'month' in k: continue               # month ends come from the calendar, which is known in advance
            for j in (0, 1): assert (part[k][j] == full[k][j][:cut]).all(), k

def test_stop_gap_fills_at_the_open():
    i = pd.date_range('2024-01-01', periods=40); d = pd.DataFrame(dict(open=100., high=101., low=99., close=100., volume=1.), i); d.iloc[31:, :4] = 80.
    t = survey.trades(d, 'metal', [25], np.zeros(40, bool), 2.5, 20); assert len(t) == 1 and t[0][1] == i[31] and abs(t[0][2] + t[0][3] + 4) < 1e-9
