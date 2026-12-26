"""Runs quantconnect/falcon_check.py on a small stand-in for QuantConnect, to catch plain mistakes. It is not QuantConnect."""
import sys, types, pathlib, datetime as dt
import numpy as np, pytest
SRC = (pathlib.Path(__file__).parents[1]/'quantconnect/falcon_check.py').read_text(encoding='utf-8'); NS = types.SimpleNamespace
class Tk:
    def __init__(s, **k): s.__dict__.update(k); s.status = 'new'
    def cancel(s): s.status = 'canceled' if s.status == 'new' else s.status
class Algo:
    def __getattr__(s, n):
        if n.startswith('set_') : return lambda *a, **k: s.__dict__.setdefault('stats', {}).update({a[0]: a[1]}) if n == 'set_runtime_statistic' else None
        raise AttributeError(n)
    universe_settings = NS(); is_warming_up = False; orders = None
    def add_equity(s, n, r): return NS(symbol=n)
    def add_universe(s, f): pass
    def log(s, t): s.__dict__.setdefault('logs', []).append(t)
    def put(s, **k): t = Tk(**k); s.orders.append(t); return t
    def market_on_open_order(s, sym, q, tag=''): return s.put(sym=sym, q=q, kind='moo', px=0)
    def limit_order(s, sym, q, px, tag=''): return s.put(sym=sym, q=q, kind='lim', px=px)
    def stop_market_order(s, sym, q, px, tag=''): return s.put(sym=sym, q=q, kind='stop', px=px)
def world(strategy, n=900, k=70):
    mod = types.ModuleType('AlgorithmImports'); mod.__dict__.update(QCAlgorithm=Algo, FeeModel=object, OrderFee=None, CashAmount=None, Resolution=NS(DAILY=1), DataNormalizationMode=NS(ADJUSTED=1), Universe=NS(UNCHANGED='same'), TradeBar=1, OrderStatus=NS(FILLED='filled', CANCELED='canceled'), timedelta=dt.timedelta); sys.modules['AlgorithmImports'] = mod
    g = {}; exec(SRC.replace('STRATEGY = "smooth"', f'STRATEGY = "{strategy}"', 1), g); a = g['FalconPeakCheck'](); a.orders = []; r = np.random.default_rng(1); names = ['SPY'] + [f'S{i}' for i in range(k)]; m = r.normal(.0012, .009, n); C = {s: 50*np.exp(np.cumsum(m + (0 if s == 'SPY' else r.normal(.0003, .012, n)))) for s in names}
    a.initialize(); hist = lambda s, t: [NS(open=C[s][i]*.999, high=C[s][i]*1.01, low=C[s][i]*.99, close=C[s][i], end_time=days[i]) for i in range(max(0, t - 259), t + 1)]; days = []; d = dt.datetime(2020, 1, 1, 16)
    while len(days) < n: days += [d] if d.weekday() < 5 else []; d += dt.timedelta(days=1)
    class H:
        def __getitem__(s, _): return lambda sym, *x: hist(sym, a.t - 1)
    a.history = H(); a.t = 0; a.on_securities_changed(NS(added_securities=[NS(symbol='SPY')], removed_securities=[])); inn = {'SPY'}; most = 0
    for t in range(1, n):
        a.t = t; a.time = days[t]; a.portfolio = NS(total_portfolio_value=1e6); a.is_warming_up = t < 300; u = a.choose([NS(symbol=s, has_fundamental_data=s != 'SPY', price=C[s][t], dollar_volume=1e6*(i + 1)) for i, s in enumerate(names)])
        if u != 'same': new = set(u) | {'SPY'}; a.on_securities_changed(NS(added_securities=[NS(symbol=s) for s in new - inn], removed_securities=[NS(symbol=s) for s in inn - new])); inn = new
        bar = {s: NS(open=C[s][t-1]*1.0005, high=max(C[s][t], C[s][t-1])*1.006, low=min(C[s][t], C[s][t-1])*.994, close=C[s][t], end_time=days[t]) for s in names}
        for o in [o for o in a.orders if o.status == 'new']:
            b = bar[o.sym]; px = b.open if o.kind == 'moo' else min(b.open, o.px) if o.kind == 'lim' and b.low <= o.px else min(b.open, o.px) if o.kind == 'stop' and b.low <= o.px else None
            if px and o.status == 'new': o.status = 'filled'; a.on_order_event(NS(status='filled', symbol=o.sym, fill_price=px, fill_quantity=o.q))
        class B(dict): contains_key = dict.__contains__
        a.on_data(NS(bars=B(bar))); most = max(most, len(a.trades)); held = {s: x['qty'] for s, x in a.trades.items()}; net = {}
        for o in a.orders:
            if o.status == 'filled': net[o.sym] = net.get(o.sym, 0) + o.q
        assert {s: q for s, q in net.items() if q} == held          # never a leftover or a short position
    a.on_end_of_algorithm(); return a, g, most
@pytest.mark.parametrize('s', ['smooth', 'dip', 'rsi2'])
def test_runs_and_never_leaves_a_position_behind(s): a, g, most = world(s); assert len(a.done) > 5 and 0 < most <= g['RULES'][s]['slots'] and 'FP avg R' in a.stats
def test_formulas_match_ours():
    import pandas as pd; sys.path[:0] = ['research/round2', '.']; import lib
    g = world('smooth', 330)[1]; r = np.random.default_rng(4); c = pd.Series(50*np.exp(np.cumsum(r.normal(0, .02, 400)))); W = {k: pd.DataFrame({'X': c*v}) for k, v in dict(open=1, high=1.01, low=.985, close=1, volume=1).items()} | dict(elig=pd.DataFrame({'X': [True]*400}), mkt=c); F = lib.feats(W, 'stock'); x = c.to_numpy()
    b = np.array([W[k]['X'].to_numpy() for k in ('open', 'high', 'low', 'close')]).T; np.testing.assert_allclose([g['strength'](x), g['smoothness'](x), g['atr'](b, 20), g['rsi2'](x[-260:])], [F['raw'].X.iloc[-1], F['smooth'].X.iloc[-1], F['atr'].X.iloc[-1], F['mrsi'].iloc[-1]], rtol=1e-6)
