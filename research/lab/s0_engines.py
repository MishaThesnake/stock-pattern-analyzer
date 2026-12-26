"""The BASE S0 rule (fixed 2R exit) in other engines, no shared trade logic: only the bars, signals and stops are handed over, and engine 2 rebuilds the signals too.
  python s0_engines.py prep|vector|backtrader|backtesting   (lab environment)      python s0_engines.py vectorbt   (VectorBT environment)
Two trades in one bar, and a stop on the entry bar, are where engines differ; see compare()."""
import sys; sys.path[:0] = ['.', 'research/lab']
import numpy as np, pandas as pd
SYMS = ['XAUUSD', 'EURUSD', 'GBPUSD', 'USDJPY']; D = 'data/cache/eng_'; START = '2016-01-01'

def prep():
    import s0; from falcon import fx
    for sym in SYMS:
        d = s0.one_hour(fx.hourly(sym)); T = []; f = d.copy()
        for short in (False, True):
            x = fx.mirror(d) if short else d; S, A = s0.signals(x, {s0.BASE}); g, st = S[s0.BASE]; k = 's' if short else 'l'; f['sig_' + k] = g; f['stop_' + k] = abs(st); f['atr'] = A
            t = s0.run(d[d.index >= START], dict(side=0, swap=0), short, only={s0.BASE}) if False else s0.run(d, dict(side=0, swap=0), short, only={s0.BASE}); T.append(t)
        f.to_parquet(D + sym + '.parquet'); pd.concat(T).to_parquet(D + sym + '_numba.parquet')

def load(sym): f = pd.read_parquet(D + sym + '.parquet'); return f
def sides(f):
    """Yields side, sign, signal, stop, with signals only from START."""
    ok = f.index >= START
    for k, g in (('l', 1), ('s', -1)): yield k, g, (f['sig_' + k] & ok).to_numpy(), f['stop_' + k].to_numpy()

def vector(sym):
    """Engine 2: everything rebuilt from the written rules with array operations; each signal is resolved on its own window, then overlapping ones are dropped."""
    d = load(sym)[['open', 'high', 'low', 'close']]; out = []; N = len(d)
    for k, g in (('l', 1), ('s', -1)):
        o, h, l, c = (d[x].to_numpy()*g for x in (('open', 'high', 'low', 'close') if g > 0 else ('open', 'low', 'high', 'close'))); s = pd.Series(c, d.index); E = lambda x, n: x.ewm(span=n, adjust=False).mean(); H = s.groupby((d.index - pd.Timedelta(seconds=1)).floor('4h') + pd.Timedelta(hours=4)).last(); up = ((E(H, 50) > E(H, 200)) & (H > E(H, 50))); up = up.astype(int).reindex(d.index, method='ffill').fillna(0).to_numpy() == 1
        pc = np.r_[np.nan, c[:-1]]; tr = np.fmax(h - l, np.fmax(abs(h - pc), abs(l - pc))); atr = pd.Series(tr).rolling(14).mean().to_numpy(); dc = np.diff(c, prepend=np.nan); a = lambda x: pd.Series(x).ewm(alpha=1/14, adjust=False).mean().to_numpy(); rsi = 100*a(np.clip(dc, 0, None))/(a(np.clip(dc, 0, None)) + a(np.clip(-dc, 0, None))); e20 = E(s, 20).to_numpy(); win = np.lib.stride_tricks.sliding_window_view
        pad = lambda x, n: np.r_[np.full(n, np.nan), x]; low8 = pad(win(l, 8).min(1), 7); touch = pad(win((l <= e20).astype(float), 8).max(1), 7) == 1; hi3 = pad(win(h, 3).max(1), 3)[:N]; sig = up & touch & (c > e20) & (c > hi3) & (rsi > 50) & (rsi > np.r_[np.nan, rsi[:-1]]) & (np.arange(N) >= 1000) & (d.index >= START); st = low8 - .25*atr
        i = np.flatnonzero(sig); i = i[i + 122 < N]; e = o[i+1]; r = e - st[i]; ok = (r >= .5*atr[i]) & (r <= 6*atr[i]); i, e, r = i[ok], e[ok], r[ok]; W = i[:, None] + 1 + np.arange(120); hs, ht = l[W] <= (e - r)[:, None], h[W] >= (e + 2*r)[:, None]; fs, ft = np.where(hs.any(1), hs.argmax(1), 999), np.where(ht.any(1), ht.argmax(1), 999); w = np.minimum(np.minimum(fs, ft), 120); x = i + 1 + w
        px = np.where(w == 120, o[x], np.where(fs <= ft, np.where(w > 0, np.minimum(o[x], e - r), e - r), np.where(w > 0, np.maximum(o[x], e + 2*r), e + 2*r))); free = -1
        for n in range(len(i)):
            if i[n] >= free: out.append((k, d.index[i[n]+1], d.index[x[n]], g*e[n], g*(e[n] - r[n]), g*px[n])); free = x[n] if w[n] < 120 else x[n] - 1
    return pd.DataFrame(out, columns=['side', 'entry_date', 'exit_date', 'entry', 'stop', 'exit'])

def bt_run(sym):
    """Engine 3: Backtrader with real bracket orders."""
    import backtrader as bt
    f = load(sym); out = []
    for k, g, sig, stop in sides(f):
        A = f.atr.to_numpy()
        class St(bt.Strategy):
            def __init__(s): s.o = []; s.e = None
            def notify_order(s, o):
                if o.status != o.Completed: return
                if s.e is None: s.e = (s.data.datetime.datetime(0), o.executed.price, len(s)); p, st = o.executed.price, s.st; q = (s.sell if g > 0 else s.buy); a = q(exectype=bt.Order.Stop, price=st); s.o = [a, q(exectype=bt.Order.Limit, price=p + 2*(p - st), oco=a)]
                else: out.append((k, s.e[0], s.data.datetime.datetime(0), s.e[1], s.st, o.executed.price)); s.e = None; s.o = []
            def next(s):
                i = len(s) - 1
                if s.position:
                    if s.e and len(s) - s.e[2] >= 119 and s.o: [s.cancel(x) for x in s.o]; s.o = []; s.close()
                elif s.e is None and sig[i] and i + 1 < len(f):
                    r = (f.open.iat[i+1] - stop[i])*g          # distance check at the next open, as the rule says
                    if .5*A[i] <= r <= 6*A[i]: s.st = stop[i]; (s.buy if g > 0 else s.sell)()
        C = bt.Cerebro(stdstats=False); C.adddata(bt.feeds.PandasData(dataname=f[['open', 'high', 'low', 'close']].assign(volume=0))); C.addstrategy(St); C.broker.setcash(1e9); C.run()
    return pd.DataFrame(out, columns=['side', 'entry_date', 'exit_date', 'entry', 'stop', 'exit'])

def bp_run(sym):
    """Engine 4: backtesting.py with stop and target attached to the order."""
    from backtesting import Backtest, Strategy
    f = load(sym); out = []; df = f[['open', 'high', 'low', 'close']].set_axis(['Open', 'High', 'Low', 'Close'], axis=1)
    for k, g, sig, stop in sides(f):
        A = f.atr.to_numpy(); O = f.open.to_numpy()
        class St(Strategy):
            def init(s): pass
            def next(s):
                i = len(s.data) - 1
                if s.position:
                    if s.trades[0].tp is None: s.trades[0].tp = s.tp          # see below
                    if i - s.trades[0].entry_bar >= 119: s.position.close()
                elif sig[i] and i + 1 < len(f):
                    r = (O[i+1] - stop[i])*g
                    if .5*A[i] <= r <= 6*A[i]:          # it refuses a target already behind the last close, so that one is set a bar later
                        s.tp = O[i+1] + 2*g*r; good = (s.tp - f.close.iat[i])*g > 0; (s.buy if g > 0 else s.sell)(size=1, sl=stop[i], tp=s.tp if good else None)
        t = Backtest(df, St, cash=1e9, finalize_trades=False).run()._trades; out.append(pd.DataFrame(dict(side=k, entry_date=t.EntryTime, exit_date=t.ExitTime, entry=t.EntryPrice, stop=t.SL, exit=t.ExitPrice)))
    return pd.concat(out)

def vbt_run(sym):
    """Engine 5: VectorBT from_signals. Stops are given as a fraction of the entry price."""
    import vectorbt as vbt
    f = load(sym); out = []
    for k, g, sig, stop in sides(f):
        nx = f.open.shift(-1).to_numpy(); r = (nx - stop)*g; A = f.atr.to_numpy(); ok = sig & (r >= .5*A) & (r <= 6*A); e = pd.Series(ok, f.index).shift(fill_value=False).to_numpy(); fr = pd.Series(r/nx).shift().to_numpy(); kw = dict(entries=e, exits=False) if g > 0 else dict(short_entries=e, short_exits=False, entries=False, exits=False)
        p = vbt.Portfolio.from_signals(f.close, price=f.open, open=f.open, high=f.high, low=f.low, sl_stop=fr, tp_stop=2*fr, stop_entry_price='fillprice', size=1, init_cash=1e9, freq='1h', **kw); t = p.trades.records; t = t[t.status == 1]; j = t.entry_idx.to_numpy(); out.append(pd.DataFrame(dict(side=k, entry_date=f.index[j], exit_date=f.index[t.exit_idx], entry=t.entry_price.to_numpy(), stop=t.entry_price.to_numpy()*(1 - g*fr[j]), exit=t.exit_price.to_numpy())))
    return pd.concat(out)

if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'prep': prep()
    else:
        fn = dict(vector=vector, backtrader=bt_run, backtesting=bp_run, vectorbt=vbt_run)[a]
        for s in SYMS: t = fn(s); t.reset_index(drop=True).to_parquet(f'{D}{s}_{a}.parquet'); print(a, s, len(t), flush=True)
