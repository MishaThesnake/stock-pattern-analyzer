"""Breakout 'close beyond', 2R exit, recomputed bar by bar without any of the fast code, must give the same trades."""
import numpy as np, pytest
from falcon import fx
from tests.test_fx import H

def naive(d, N=30, width=8, side=.01, swap=.005):
    o, h, l, c = (d[k].tolist() for k in ('open', 'high', 'low', 'close')); ix = d.index; tr = [h[0]-l[0]] + [max(h[i]-l[i], abs(h[i]-c[i-1]), abs(l[i]-c[i-1])) for i in range(1, len(c))]; atr = lambda i: sum(tr[i-13:i+1])/14
    def box(i): hi, lo, a = max(h[i-N+1:i+1]), min(l[i-N+1:i+1]), atr(i); return hi, lo, hi - lo <= width*a and sum(h[j] >= max(h[j-N+1:j+1]) - .5*atr(j) for j in range(i-N+1, i+1)) >= 2 and sum(l[j] <= min(l[j-N+1:j+1]) + .5*atr(j) for j in range(i-N+1, i+1)) >= 2
    out, t = [], 260
    while t < len(c) - 1:
        hi, lo, ok = box(t-1); hp = max(h[t-1-N:t-1])
        if not (ok and c[t] > hi and c[t-1] <= hi): t += 1; continue
        e, s, a = o[t+1], hi - atr(t), atr(t); r = e - s
        if not .5*a <= r <= 8*a: t += 1; continue
        k = t + 1; x = None
        while x is None and k < len(c):
            if k == t + 1 + 180: x = o[k]; nxt = k - 1
            elif l[k] <= s: x = min(o[k], s) if k > t + 1 else s; nxt = k
            elif h[k] >= e + 2*r: x = max(o[k], e + 2*r) if k > t + 1 else e + 2*r; nxt = k
            else: k += 1
        if x is None: break
        days = (ix[k] - ix[t+1]).total_seconds()/86400; cost = (abs(e) + abs(x))*side/100 + abs(e)*swap/100*days; out.append((t + 1, k, (x - e - cost)/r)); t = max(nxt, t + 1)
    return out

@pytest.mark.parametrize('short', [False, True])
def test_fast_simulator_matches_a_plain_loop(short):
    f = fx.Frame(H, '4H', short); q = fx.breakout(f)['close beyond', '30 bars', 'wide range', 'no filter']; a = fx.trades(f, q, '2R', dict(side=.01, swap=.005)); b = naive(f.d)
    assert len(a) > 20 and [x[:2] for x in a] == [x[:2] for x in b]; np.testing.assert_allclose([x[2] for x in a], [x[2] for x in b], rtol=1e-6)
