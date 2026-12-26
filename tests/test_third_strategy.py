"""Runs quantconnect/third_strategy.py on a small stand-in for QuantConnect, to catch plain mistakes before the long run."""
import sys, types, pathlib, datetime as dt, numpy as np
NS = types.SimpleNamespace
def test_whole_run():
    class Algo:
        universe_settings = NS(); is_warming_up = False
        def __getattr__(s, n):
            if n.startswith('set_'): return lambda *a, **k: None
            raise AttributeError(n)
        def add_equity(s, n, r): return NS(symbol=n)
        def add_universe(s, f): pass
        def log(s, t): s.__dict__.setdefault('logs', []).append(t)
    m = types.ModuleType('AlgorithmImports'); m.__dict__.update(QCAlgorithm=Algo, Resolution=NS(DAILY=1), DataNormalizationMode=NS(ADJUSTED=1), Universe=NS(UNCHANGED='same'), TradeBar=1, timedelta=dt.timedelta); sys.modules['AlgorithmImports'] = m
    g = {}; exec((pathlib.Path(__file__).parents[1]/'quantconnect/third_strategy.py').read_text(encoding='utf-8'), g); a = g['FalconPeakSearch'](); a.initialize()
    n, r = 1500, np.random.default_rng(2); names = ['SPY'] + [f'S{i}' for i in range(65)]; mk = r.normal(.0012, .011, n); C = {s: 50*np.exp(np.cumsum(mk + (0 if s == 'SPY' else r.normal(0, .015, n)))) for s in names}; days = []; d = dt.datetime(1998, 1, 1, 9, 30)
    while len(days) < n: days += [d] if d.weekday() < 5 else []; d += dt.timedelta(days=1)
    V = {s: r.uniform(1, 5)*1e6 for s in names}; bar = lambda s, i: NS(open=C[s][i-1]*(1 + .002*((i*7) % 5 - 2)), high=max(C[s][i], C[s][i-1])*1.006, low=min(C[s][i], C[s][i-1])*.994, close=C[s][i], volume=V[s], time=days[i])
    class H:
        def __getitem__(s, _): return lambda sym, *x: [bar(sym, i) for i in range(max(1, a.t - 260), a.t)] if sym != 'SPY' or a.t else []
    class B(dict): contains_key = dict.__contains__
    a.history = H(); a.t = 1; inn = set()
    for t in range(1, n):
        a.t, a.time = t, days[t]; dead = {'S3'} if t > 900 else set()
        u = a.choose([NS(symbol=s, has_fundamental_data=s != 'SPY', price=C[s][t], dollar_volume=V[s]*C[s][t]) for s in names if s not in dead])
        if u != 'same': new = set(u) | {'SPY'}; a.on_securities_changed(NS(added_securities=[NS(symbol=s) for s in new - inn], removed_securities=[])); inn = new
        a.on_data(NS(bars=B({s: bar(s, t) for s in inn - dead})))
    a.on_end_of_algorithm(); assert a.logs[0].startswith('FP data') and 'members a day 50' in a.logs[0], a.logs[0]
    assert sum(' n ' in x for x in a.logs) >= 7, a.logs
