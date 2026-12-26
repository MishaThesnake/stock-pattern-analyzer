import numpy as np, pandas as pd, requests
from falcon import data, gold
import monitor
NOW = pd.Timestamp('2026-12-23 09:30')
def hours(end='2026-12-23 09:00'):
    i = pd.date_range('2026-12-14', end, freq='h'); c = 3600 + np.arange(len(i))*.1; return pd.DataFrame(dict(open=c, high=c + 1, low=c - 1, close=c), index=i)
def perp(k=1.002):
    h = hours(); d = h.close.groupby(h.index.normalize()).last()[:-1]*k; return pd.DataFrame(dict(open=d, high=d, low=d, close=d, volume=1.))

def test_scaled_weekday_bars(monkeypatch):
    monkeypatch.setattr(gold, 'ask', hours); d = gold.days(perp(), NOW); h = hours()['2026-12-23':]
    assert d.index[-1] == pd.Timestamp('2026-12-23') and (d.index.dayofweek < 5).all(); np.testing.assert_allclose(d.iloc[-1][['open', 'high', 'low', 'close']].astype(float), [h.open.iloc[0]*1.002, h.high.max()*1.002, h.low.min()*1.002, h.close.iloc[-1]*1.002])

def test_old_or_odd_prices_are_refused(monkeypatch):
    monkeypatch.setattr(gold, 'ask', lambda: hours('2026-12-23 05:00')); assert gold.days(perp(), NOW) is None
    monkeypatch.setattr(gold, 'ask', hours); assert gold.days(perp(1.05), NOW) is None
    monkeypatch.setattr(gold, 'ask', lambda: None); assert gold.days(perp(), NOW) is None

def test_used_only_for_gold_and_only_when_binance_fails(tmp_path, monkeypatch):
    def bad(*a, **k): raise requests.ConnectionError
    monkeypatch.setattr(requests, 'get', bad); monkeypatch.setattr(monitor.time, 'sleep', lambda s: None); monkeypatch.setattr(data, 'CACHE', tmp_path); today = pd.Timestamp.now('UTC').tz_localize(None).normalize()
    b = pd.DataFrame(dict(open=[1., 3.], high=[2., 4.], low=[1., 3.], close=[2., 4.], volume=[0., 0.]), index=[today - pd.Timedelta(days=1), today]); n = []; monkeypatch.setattr(gold, 'days', lambda d: n.append(1) or b)
    old = b.iloc[:1].copy(); old.index = [today - pd.Timedelta(days=2)]
    for p in ('XAUUSDT', 'XAGUSDT'): old.to_csv(tmp_path/f'fut_{p}.csv')
    g, ok = data.futures('XAUUSDT'); assert ok and g.index[-1] == today - pd.Timedelta(days=1) and len(pd.read_csv(tmp_path/'fut_XAUUSDT.csv')) == 1
    s, ok = data.futures('XAGUSDT'); assert not ok and len(s) == 1
    assert monitor.forming('metal', 'XAUUSDT').close.iloc[0] == 4 and monitor.forming('metal', 'XAGUSDT') is None and len(n) == 2
