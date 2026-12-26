"""Chart footprints from daily price and volume: where heavy selling or buying showed on the chart.

Only daily OHLCV is used, so this shows WHERE volume met a price reversal, never WHO traded (no order data).
- Selling footprint: a day on 1.5x+ its 50-day volume that closed in the bottom 40% of its range, or fell 2%+ from the open.
  Zone = the body top to the high of that day (where the sellers showed up).
- Buying footprint: a day on 1.5x+ volume that closed in the top 40% of its range, or rose 2%+ from the open.
  Zone = the low to the body bottom.
- A zone is dropped once a later close goes clean through it (above a selling zone, below a buying zone).
"""
import numpy as np, pandas as pd

VOL, WICK, MOVE, LOOK = 1.5, .4, .02, 250

def zones(d, upto=None, look=LOOK):
    """d: frame with open, high, low, close, volume (date index). upto: last bar to use (position, inclusive).
    Returns a list of dicts: kind ('sell'/'buy'), lo, hi, date, vol (multiple of the 50-day average)."""
    z = len(d) - 1 if upto is None else upto
    o, h, l, c, v = (d[k].to_numpy(float) for k in ('open', 'high', 'low', 'close', 'volume'))
    av = pd.Series(v).rolling(50, min_periods=20).mean().shift().to_numpy()
    out = []
    for i in range(max(1, z - look), z - 1):
        if not (av[i] > 0 and v[i] >= VOL*av[i]) or h[i] <= l[i]: continue
        pos = (c[i] - l[i])/(h[i] - l[i]); later = c[i+1:z+1]
        if pos <= WICK or c[i] <= o[i]*(1 - MOVE):
            lo, hi = max(o[i], c[i]), h[i]
            if not (later > hi).any(): out.append(dict(kind='sell', lo=lo, hi=hi, date=d.index[i], vol=v[i]/av[i]))
        elif pos >= 1 - WICK or c[i] >= o[i]*(1 + MOVE):
            lo, hi = l[i], min(o[i], c[i])
            if not (later < lo).any(): out.append(dict(kind='buy', lo=lo, hi=hi, date=d.index[i], vol=v[i]/av[i]))
    return out

def near(d, upto, price, r):
    """Nearest selling zone above and buying zone below `price`, with distance in R (r = stop distance)."""
    Z = zones(d, upto); up = [x for x in Z if x['kind'] == 'sell' and x['hi'] > price]; dn = [x for x in Z if x['kind'] == 'buy' and x['lo'] < price]
    s = min(up, key=lambda x: max(x['lo'], price)) if up else None; b = max(dn, key=lambda x: min(x['hi'], price)) if dn else None
    return dict(sell=s, sell_R=None if s is None else max(0., s['lo'] - price)/r, buy=b, buy_R=None if b is None else max(0., price - b['hi'])/r)
