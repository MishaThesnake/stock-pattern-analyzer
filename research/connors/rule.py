"""FINAL RULE of the stock desk: buy the six strongest stocks on the first oversold market day of the week.
Usage: python research/connors/rule.py build | check | holdout     (holdout runs once: it refuses if trades.csv exists)

Market line: the average daily return of all US stocks on file, compounded.
1. At the close, the market line's 2-day RSI is below 20, and no trade has been opened for next-day entry in that calendar week yet.
2. Rank the FTMO stocks (252+ days of history) by strength: .4 x 63-day + .2 x (126 + 189 + 252-day) return.
3. Buy the 6 strongest not already held, at the next open. At most 6 new trades a week.
4. Stop 2.5 x ATR(20) below entry. No target. Otherwise sell at the open after 5 full days.
"""
import sys
from lib import *
from falcon.strategies import rsi
X, N, K, DAYS = 20, 6, 2.5, 5

def prepare(P):
    F = feats(P); c = F['c']; g = lambda n: c.pct_change(n, fill_method=None); s = .4*g(63) + .2*(g(126) + g(189) + g(252)); on = (rsi(F['m'], 2) < X).to_numpy()[:, None]
    return F, s.where(on & F['known'].to_numpy()).to_numpy(), F['known'].to_numpy()

def trades(P, F, score, span, cols=None, cost=1., **kw):
    return Sim(P, cost).run([(1, score)], np.arange(P['nf']) if cols is None else cols, span, F['atr'].to_numpy(), K, DAYS, N, N, F['week'], **kw)

def evaluate(span, end, seeds=100):
    P = panel(end); F, sc, kn = prepare(P); fc = np.arange(P['nf']); S = Sim(P); atr = F['atr'].to_numpy(); t = trades(P, F, sc, span); out = {}
    out['FTMO stocks'] = summary(t, span); G = [trades(P, F, sc, span, g) for g in P['groups']]; w = pd.concat(G); out['Wider list, ten groups of 45'] = summary(w, span); out['Wider list, top 6 of all 450'] = summary(trades(P, F, sc, span, np.arange(P['nf'], len(P['names']))), span)
    print(pd.DataFrame(out).T.to_string()); print('wider groups above zero:', sum(g.R.mean() > 0 for g in G), 'of 10')
    a = np.array([S.rand_days(t, fc, span, atr, K, DAYS, kn, np.random.default_rng(i)) for i in range(seeds)]); b = np.array([trades(P, F, sc, span, rng=np.random.default_rng(i), pool=kn).R.mean() for i in range(seeds)])
    for n, x in (('random stock on random days', a), ('random stock on the same days', b)): print(f'FTMO {n}: mean {x.mean():+.3f}, 5-95% {np.percentile(x, 5):+.3f} to {np.percentile(x, 95):+.3f}; rule beats {100*(t.R.mean() > x).mean():.0f}% of runs')
    i = np.arange(P['nf'], len(P['names'])); a = np.mean([Sim(P).rand_days(w, i, span, atr, K, DAYS, kn, np.random.default_rng(q)) for q in range(5)]); b = np.mean([trades(P, F, sc, span, g, rng=np.random.default_rng(q), pool=kn).R.mean() for g in P['groups'] for q in range(3)]); print(f'Wider list random: any day {a:+.3f}, same days {b:+.3f}')
    y = lambda t: t.groupby(t.entry_date.dt.year).R.agg(['size', 'mean', 'sum']).round(3); print(pd.concat({'FTMO': y(t), 'Wider': y(w)}, axis=1).to_string())
    print('entry days:', t.entry_date.nunique(), '| avgR without best 5 entry days:', round(t[~t.entry_date.isin(t.groupby('entry_date').R.sum().nlargest(5).index)].R.mean(), 3), '| worst entry day sum R:', round(t.groupby('entry_date').R.sum().min(), 1), '| days held:', round((t.exit_date - t.entry_date).dt.days.mean(), 1), '| stopped:', round(100*(t.exit <= t.stop).mean()), '%')
    e = t.sort_values('exit_date').R.cumsum(); print('total R', round(e.iloc[-1], 1), '| worst drop in closed R:', round((e - e.cummax().clip(lower=0)).min(), 1)); print('most traded:', t.sym.value_counts().head(8).to_dict()); return t

def naive(P, span):
    """Second implementation, plain loops and separate arithmetic. Checks fills, stops, costs and selection."""
    n = P['names'][:P['nf']]; D = {s: pd.DataFrame({k: P[k][s] for k in data.COLS}) for s in n}; idx = P['idx']; lvl = [1.]; al = P['close'].to_numpy()
    for i in range(1, len(idx)): z = al[i]/al[i - 1] - 1; lvl.append(lvl[-1]*(1 + z[np.isfinite(z)].mean()))
    up = dn = None; R = [np.nan]
    for i in range(1, len(lvl)): d = lvl[i] - lvl[i - 1]; u, q = max(d, 0), max(-d, 0); up, dn = (u, q) if up is None else ((up + u)/2, (dn + q)/2); R.append(100*up/(up + dn) if up + dn else np.nan)
    out = []; busy = {}; done = set()
    for i in range(252, len(idx) - 1):
        wk = tuple(idx[i + 1].isocalendar())[:2]
        if not span[0] <= idx[i + 1] <= span[1] or wk in done or not R[i] < X: continue
        rank = []
        for s in n:
            c = D[s].close.to_numpy()[i - 252:i + 1]
            if np.isfinite(c[[-64, -127, -190, 0, -1]]).all() and np.isfinite(c[-200:]).all(): rank.append((.4*(c[-1]/c[-64] - 1) + .2*(c[-1]/c[-127] + c[-1]/c[-190] + c[-1]/c[0] - 3), s))
        for _, s in sorted(rank, reverse=True):
            if busy.get(s, -1) > i + 1 or sum(x[-1] == wk for x in out) == N: continue
            o, h, l, c = (D[s][k].to_numpy() for k in data.COLS[:4]); tr = [max(h[q] - l[q], abs(h[q] - c[q - 1]), abs(l[q] - c[q - 1])) for q in range(i - 19, i + 1)]; e = o[i + 1]; w = K*sum(tr)/20; st = e - w; x = i + 1
            while True:
                if x == i + 1 + DAYS: px = o[x]; break
                if l[x] <= st: px = min(o[x], st) if x > i + 1 else st; break
                if x == len(idx) - 1: px = c[x]; break
                x += 1
            cost = .054/100*(e + px) + (e + px)/2*P['sw'][n.index(s), 0]/100*(idx[x] - idx[i + 1]).days; out.append((s, idx[i + 1], idx[x], (px - e - cost)/w, wk)); busy[s] = x
        if any(x[-1] == wk for x in out): done.add(wk)
    return pd.DataFrame(out, columns=['sym', 'entry_date', 'exit_date', 'R', 'wk'])

def check():
    P = panel(); F, sc, _ = prepare(P); t = trades(P, F, sc, BUILD); key = ['sym', 'entry_date', 'exit_date']
    q = naive(P, BUILD).merge(t, on=key, how='outer', suffixes=('_naive', '')); print('second implementation:', len(t), 'trades,', int((q.R - q.R_naive).abs().lt(1e-6).sum()), 'identical,', int(q.R.isna().sum() + q.R_naive.isna().sum()), 'unmatched')
    bad = n = 0
    for d in pd.date_range('2012-02-01', '2018-11-30', periods=25):
        Z = panel(d); f, s, _ = prepare(Z); a = trades(Z, f, s, (BUILD[0], d)); a = a[a.exit_date < Z['idx'][-1]]; b = t[t.exit_date < Z['idx'][-1]]
        n += len(a); bad += len(a) != len(b) or not np.allclose(a.R.to_numpy(), b.R.to_numpy()) or list(a.sym) != list(b.sym); i = len(Z['idx']) - 1; bad += not np.array_equal(s, sc[:i + 1], equal_nan=True) and not np.allclose(s, sc[:i + 1], equal_nan=True)
    print('look-ahead test: 25 cut dates,', n, 'trades compared,', bad, 'cuts with any difference')
    j = P['idx'].get_indexer(t.entry_date); o = P['open'].to_numpy()[j, [P['names'].index(x) for x in t.sym]]; print('entries equal to that day\'s open:', bool(np.allclose(o, t.entry)), '| signal RSI < 20 the day before for all:', bool((rsi(F['m'], 2).to_numpy()[j - 1] < X).all()))

if __name__ == '__main__':
    m = sys.argv[1]; pd.set_option('display.width', 300)
    if m == 'check': check()
    if m == 'build': evaluate(BUILD, BUILD[1])
    if m == 'holdout':
        f = HERE/'trades.csv'
        if f.exists(): sys.exit('hold-out already used: see trades.csv and holdout.txt')
        t = evaluate(HOLD, HOLD[1]); t.assign(side='long').to_csv(f, index=False)
