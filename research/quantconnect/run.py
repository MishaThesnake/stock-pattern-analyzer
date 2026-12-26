"""Parts A, B, C, E of PROTOCOL.md on our own data. Part D runs on QuantConnect only. Usage: run.py A|BE|C"""
import sys; sys.path[:0] = ['.', 'research/quantconnect']
import itertools, numpy as np, pandas as pd, bench as b
from numba import njit
F, c, days = b.F, b.c, b.days; say = lambda *a: print(*a, flush=True)

@njit
def outcomes(O, L, C, A, X, N, k, hold, side, night):
    """R of buying every share at every open, with these exits and a stop from day one."""
    T, J = O.shape; R = np.full((T, J), np.nan)
    for j in range(J):
        for t in range(1, T):
            o, a = O[t, j], A[t-1, j]
            if not (o > 0 and a > 0) or k*a >= .5*o: continue
            r = max(k*a, .005*o); st = o - r; px = np.nan; z = t; leave = False; last = C[t, j]
            for i in range(t, T):
                if C[i, j] != C[i, j]:
                    if i - z > 7: px = last; break
                    continue
                if leave: px = O[i, j]; z = i; break
                if L[i, j] <= st: px = st if i == t else min(O[i, j], st); z = i; break
                z = i; last = C[i, j]; leave = i - t + 1 >= hold or X[i, j]
            if px == px: R[t, j] = (px - o - side*(px + o) - night*o*(N[z] - N[t]))/r
    return R

def grid(F):
    c = F['close']; dn = c < c.shift(); X = (c > F['ma5']).to_numpy(bool); A = F['atr'].to_numpy(float); P = [F[x].to_numpy(float) for x in ('open', 'low', 'close')]; rows = []
    base = F['elig'] & (c > F['ma50']) & (F['ma50'] > F['ma200']); mok = F['mok'].to_numpy(bool)[:, None]
    for k, hold in itertools.product((2., 2.5, 3.), (7, 10, 13)):
        Rt = outcomes(*P, A, X, b.N, k, hold, b.SIDE, b.NIGHT)
        for n, rs in itertools.product((2, 3, 4), (.6, .7, .8)):
            g = base & (F['rs'] >= rs); s = g.copy()
            for i in range(n): s &= dn.shift(i, fill_value=False)
            s &= F['mok'].to_numpy()[:, None]; t = b.sim(F['raw'].where(s), c > F['ma5'], k=k, hold=hold, per=3, slots=8)
            G = g.to_numpy(bool)[t.s.unique()]; day = pd.Series([np.nanmean(Rt[i+1][G[q]]) for q, i in enumerate(t.s.unique())], t.s.unique()); rows.append((n, rs, k, hold, len(t), 100*(t.R > 0).mean(), t.R.mean(), t.s.map(day).mean()))
    return pd.DataFrame(rows, columns='days strength stop hold n win R same_day'.split())

def boot(t, good, n=10000):
    m = t.date.dt.to_period('M').to_numpy(); u, i = np.unique(m, return_inverse=True); g = np.zeros((len(u), 4)); np.add.at(g, (i, np.where(good, 0, 2)), t.R.to_numpy()); np.add.at(g, (i, np.where(good, 1, 3)), 1.)
    q = np.random.default_rng(7).integers(0, len(u), (n, len(u))); x = g[q].sum(1); return float(np.mean(x[:, 0]/np.maximum(x[:, 1], 1) <= x[:, 2]/np.maximum(x[:, 3], 1)))

def main(part):
    R = b.rules()
    if part == 'A':
        z = grid(F); z.to_csv('reports/qc_down3_grid.csv', index=False, float_format='%.4f'); say(f"A cells {len(z)}: above 0R {100*(z.R > 0).mean():.0f}%, beat same-day group {100*(z.R > z.same_day).mean():.0f}%, median R {z.R.median():+.3f}, median same-day {z.same_day.median():+.3f}"); mid = z[(z.days == 3) & (z.strength == .7) & (z['stop'] == 2.5) & (z.hold == 10)]; say(mid.round(3).to_string(index=False))
        for k in ('days', 'strength', 'stop', 'hold'): say(k, z.groupby(k)[['R', 'same_day', 'n']].mean().round(3).to_dict('index'))
    if part == 'BE':
        for n in ('RSI2', 'DIP'):
            for q in (True, False): t = b.sim(*R[n][:2], day1=q, **R[n][2]); say(f"B {n} stop on day one {q}: n {len(t)}, win {100*(t.R > 0).mean():.0f}%, R {t.R.mean():+.3f}, stopped that day {100*(t.a == t.z).mean():.1f}%")
        g = pd.read_csv('data/cache/gics.csv'); m = dict(zip(g.Symbol.str.replace('.', '-'), g['GICS Sector'])); sec = [m.get(x, x) for x in b.names]
        for cap in (1, 2, 3, None):
            T = pd.concat([b.sim(*R[n][:2], cap=cap, sector=sec, **R[n][2]).assign(rule=n) for n in R]).drop_duplicates(['a', 'j']); day = T.groupby('z').R.sum(); e = day.sort_index().cumsum(); say(f"E at most {cap} per sector per rule: n {len(T)}, {len(T)/((days[-1]-days[b.START]).days/7):.2f}/wk, R {T.R.mean():+.3f}, worst day {day.min():+.1f}R, deepest drop {(e - e.cummax()).min():+.1f}R, total {T.R.sum():+.0f}R")
    if part == 'C':
        v = pd.read_csv('data/cache/vix.csv'); v = pd.Series(v.CLOSE.to_numpy(float), pd.to_datetime(v.DATE)).reindex(days, method='ffill'); fear, spike = (v > v.rolling(50).mean()), v > v.shift().rolling(504).quantile(.9)
        g = pd.read_csv('data/cache/gics.csv'); m = dict(zip(g.Symbol.str.replace('.', '-'), g['GICS Sector'])); sec = np.array([m.get(x, '') for x in b.names]); r6 = c.pct_change(126, fill_method=None).where(F['elig']); S = pd.DataFrame({s: r6.loc[:, sec == s].mean(axis=1) for s in sorted(set(sec) - {''})}); top = S.rank(axis=1, ascending=False) <= 3
        q = pd.read_csv('data/cache/BTCUSDT.csv', index_col=0, parse_dates=True).close; bt = (q > q.rolling(50).mean()) & (q.pct_change(20) > 0); bt = bt.astype(float).where(q.rolling(50).mean().notna()); bt.index = bt.index + pd.Timedelta(days=1); bt = bt.reindex(days, method='ffill'); vol = (F['volume'] < F['volume'].shift().rolling(14).mean()).to_numpy(); third = pd.Series([15 <= (d + pd.Timedelta(days=4 - d.weekday())).day <= 21 for d in days], days); rows = []
        for n, (s, x, kw) in R.items():
            t = b.sim(s, x, **kw); i, j = t.s.to_numpy(), t.j.to_numpy(); tags = dict(FEAR=fear.to_numpy()[i].astype(float), SPIKE=spike.to_numpy()[i].astype(float), QUIET=vol[i, j].astype(float), SECTOR=np.array([np.nan if sec[y] == '' else float(top[sec[y]].iloc[a]) for a, y in zip(i, j)]), BTC=bt.to_numpy()[i], EXPIRY=third.to_numpy()[t.a].astype(float))
            for k, w in tags.items():
                ok = w == w; u, y = t[ok], w[ok] == 1; cut = '2022' if k == 'BTC' else '2016'; e = (u.date < cut).to_numpy(); f = lambda z: u.R[z].mean(); a, l = f(e & y) - f(e & ~y), f(~e & y) - f(~e & ~y); least = min((e & y).sum(), (e & ~y).sum(), (~e & y).sum(), (~e & ~y).sum()); pv = boot(u, y); rows.append((n, k, y.sum(), (~y).sum(), f(y), f(~y), a, l, pv, 'no verdict' if least < 40 else 'WORTH RECORDING' if a > 0 and l > 0 and pv < .05/18 else 'not shown'))
        z = pd.DataFrame(rows, columns='rule tag n_yes n_no R_yes R_no gap_early gap_late p verdict'.split()); z.to_csv('reports/qc_tags.csv', index=False, float_format='%.4f'); say(z.round(3).to_string(index=False))
if __name__ == '__main__': main(sys.argv[1])
