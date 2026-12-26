"""Does a market trend rule help each adopted strategy? (the owner, 2026-12-21) -> reports/market_trend.csv
Fixed before any result was seen:
  T200  the market line closed above its 200-day average on the signal day      T50  above its 50-day average
  Market line: stocks = average of all liquid US shares; metals and gold = gold; crypto = Bitcoin.
  ADD a rule only if ALL hold: kept trades beat all trades in BOTH halves; the blocked trades average below 0; dropping the same number of
  trades in random whole months does as well under 10% of the time. Every year here was seen before, so a pass is a paper rule, not proof.
F1, F3, F4 and F8 already carry T200. For them 'no rule' is shown to see what it does, and T50 is asked ON TOP of T200."""
import sys; sys.path[:0] = ['.', 'research/round2', 'research/round3']
import pickle
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
T = pd.Timestamp

def flags(m): return {'T200': m > m.rolling(200).mean(), 'T50': m > m.rolling(50).mean()}
def summary(name, rule, t, on, mid):
    """t: trades with sig (signal day), R. on: rule by day."""
    k = on.astype(float).reindex(t.sig, method='ffill').fillna(0).to_numpy() > 0; a = t.R.to_numpy(); h = (t.sig <= T(mid)).to_numpy(); g = lambda x: float(x.mean()) if len(x) else np.nan
    M = t.sig.dt.to_period('M'); codes, u = pd.factorize(M); S, C = np.bincount(codes, a), np.bincount(codes); rng = np.random.default_rng(1); need = k.sum(); r = []
    for _ in range(4000):
        o = rng.permutation(len(u)); n = np.cumsum(C[o]); q = min(np.searchsorted(n, need) + 1, len(o)); r.append(S[o[:q]].sum()/C[o[:q]].sum())
    p = np.mean(np.array(r) >= g(a[k])); x = dict(strategy=name, rule=rule, trades=len(a), all_R=g(a), kept=int(k.sum()), kept_R=g(a[k]), kept_win=100*g(a[k] > 0), blocked_R=g(a[~k]), all_h1=g(a[h]), kept_h1=g(a[k & h]), all_h2=g(a[~h]), kept_h2=g(a[k & ~h]), luck=p, total_all=a.sum(), total_kept=a[k].sum())
    x['ADD'] = bool(x['kept_h1'] > x['all_h1'] and x['kept_h2'] > x['all_h2'] and x['blocked_R'] < 0 and p < .1); return x

def stocks():
    import run3, paper_r2; from run import rule as r2rule
    b = run3.bench('G2'); fl = flags(b.F['mkt']); out = []; days = b.days
    def go(sc, kw, a, z): t = b.run(sc, a, z, **{k: v for k, v in kw.items() if k != 'd'}); t['sig'] = days[t.t0.astype(int) - 1]; return t
    for fam, g in paper_r2.CFG.items():
        A, Z = '2005-02-01', '2026-03-11'; F = dict(b.F); F['mok'] = b.F['mok'].astype(bool); s, kw = r2rule(F, fam, g); s0, kw0 = r2rule(F, fam, (*g[:-1], 0)); on = go(s, kw, A, Z); off = go(s0, kw0, A, Z)
        out += [summary(fam + ' without any rule', 'T200', off, fl['T200'], '2015-12-31'), summary(fam + ' as we trade it', 'T50', on, fl['T50'], '2015-12-31')]
    for ctl, nm in ((False, 'G2'), (True, 'G2 any growth')):
        s, kw = run3.rule(b.F, 'G2', (.1, -99, 20, 1), ctl); t = go(s, kw, '2010-07-01', '2026-03-11')
        out += [summary(nm, r, t, fl[r], '2016-12-31') for r in fl]
    return out

def daily(cls):
    from falcon.engine import run, signals
    from falcon.build import LIVE
    st = LIVE[cls][0]
    if cls == 'stock': import stocks17y; b, m = stocks17y.books('broad'); a, mid = '2011-01-03', '2018-12-31'
    else: b = {k: v for k, v in pickle.load(open('data/cache/books.pkl', 'rb')).items() if v.cls == cls}; m = b[{'metal': 'XAUUSD', 'crypto': 'BTCUSD'}[cls]].f.close; a, mid = {'metal': ('2006-01-01', '2016-06-30'), 'crypto': ('2018-01-01', '2022-06-30')}[cls]
    sig = signals(b, {cls: (st,)}); _, t = run(b, sig, T(a), T('2026-12-18'), max_open=99999, risk=1e-6)
    t['sig'] = [b[s].f.index[b[s].idx[d] - 1] for s, d in zip(t.sym, t.entry_date)]; fl = flags(m); out = [summary(f'{cls} {st}', r, t, fl[r], mid) for r in fl]
    if cls == 'stock': own = t[t.sym.isin(stocks17y.books('ftmo')[0])]; out += [summary('stock rsi2dip, FTMO shares', r, own, fl[r], mid) for r in fl]
    return out

def pit():
    """Crypto without hindsight: the 30 most traded coins at the time, dead ones included."""
    import pit_crypto as P; _, w = P.world(); t = P.S.ours(w, 'crypto', P.A, P.END); M = P.member(w, 365, 200); t = t[[bool(M[s].get(d - pd.Timedelta(days=1), False)) for s, d in zip(t.sym, t.entry_date)]].copy(); t['sig'] = t.entry_date - pd.Timedelta(days=1)
    fl = flags(w['BTCUSD'].close); return [summary('crypto trend, top 30 at the time', r, t, fl[r], P.MID) for r in fl]

def gold():
    import paper_gold as g; from falcon import fx
    f = fx.Frame(fx.hourly('XAUUSD'), '4H', False); r = fx.trades(f, fx.momentum(f)[g.RULE], g.EXIT, g.gold_cost(f)); t = pd.DataFrame([dict(sig=f.d.index[int(x[0])].normalize() - pd.Timedelta(days=1), R=x[2]) for x in r]); d = f.d.close.resample('D').last().dropna()
    fl = flags(d); return [summary('gold pullback', k, t, fl[k], '2016-12-31') for k in fl]

def safe(a):
    try: return a[0](*a[1:])
    except Exception as e: import traceback; print(a, traceback.format_exc()[-900:], flush=True); return []
if __name__ == '__main__':
    J = [(stocks,), (daily, 'stock'), (daily, 'metal'), (daily, 'crypto'), (pit,), (gold,)]
    with ProcessPoolExecutor(4) as ex: d = pd.DataFrame([r for x in ex.map(safe, J) for r in x]).round(3)
    d.to_csv('reports/market_trend.csv', index=False); pd.set_option('display.width', 250, 'display.max_columns', 30); print(d.to_string(index=False))
