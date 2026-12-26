"""Night study, terms in PROTOCOL_night.md."""
import sys; sys.path.insert(0, '.'); sys.argv = ['x', 'n']; exec(open('research/stress/run.py', encoding='utf-8').read().split("if __name__")[0])
import lib
src = open('quantconnect/qc_new_rules.py', encoding='utf-8').read(); assert src.count('out.append((s, t0,') == 1; exec(src.replace('out.append((s, t0,', 'out.append((s, j, t0,'), G)          # same simulator, also returns the share
R3 = ('RSI2', 'DIP', 'STOCH'); W = lib.panel('stock'); F = prep(W); days = F['close'].index; nm = F['close'].columns; col = ['s', 'j', 'a', 'R', 'cost']
def go(n, k=None):
    x, k0, h = MID[n]; s, leave, A, kw = rule(F, n, x, k or k0, h); t = pd.DataFrame(G['simulate'](px(F), A, signals(F, s, '2005-02-01'), None if leave is None else leave.to_numpy(bool), **kw), columns=col)
    c = F['close'].to_numpy(float); o = F['open'].to_numpy(float); t['pct'] = 100*t.R*kw['k']*A[t.s, t.j]/c[t.s, t.j]; t['rule'] = n; t['year'] = days[t.s].year; return t
T = pd.concat([go(n) for n in R3], ignore_index=True); print('baseline', {n: (len(g), round(g.R.mean(), 3)) for n, g in T.groupby('rule')})
E = pd.read_parquet('data/raw/earnings/earnings.parquet', columns=['ticker', 'first_tradeable_session']); E['t'] = E.ticker.str.replace('.', '-'); E['d'] = pd.to_datetime(E.first_tradeable_session); E = E[E.t.isin(nm) & E.d.notna()]
rep = np.zeros(F['close'].shape, bool); r = days.searchsorted(E.d); ok = (r < len(days)); rep[r[ok], nm.get_indexer(E.t[ok])] = True; recent = pd.DataFrame(rep).rolling(5, min_periods=1).max().to_numpy(bool)
vx = (F['volume'] if 'volume' in F else W['volume'].reindex(index=days, columns=nm)); quiet = (vx < vx.rolling(50, min_periods=30).mean()).to_numpy(); mk = F['mkt'] if 'mkt' in F else W['mkt']; idx = (mk.rolling(10).mean() > mk.rolling(20).mean()).to_numpy()
has = np.array([(E.t == s).sum() >= 8 for s in nm]); rng = np.random.default_rng(26)
def judge(lab, t, keep):
    t = t.assign(keep=keep); gap = lambda g: g.R[g.keep].mean() - g.R[~g.keep].mean(); half = lambda g: ((g.year <= 2015), (g.year > 2015)); p = [gap(t[h]) for h in half(t)]; by = {n: [gap(g[h]) for h in half(g)] for n, g in t.groupby('rule')}
    full = gap(t); R = t.R.to_numpy(); parts = [(np.flatnonzero(t.rule == n), int(t.keep[t.rule == n].sum())) for n in R3]; q = []
    for _ in range(2000):
        m = np.zeros(len(t), bool)
        for i, k in parts: m[rng.permutation(i)[:k]] = True
        q.append(R[m].mean() - R[~m].mean())
    beat = 100*(full > np.array(q)).mean(); held = min(p) > 0 and all(sum(v[i] > 0 for v in by.values()) >= 2 for i in (0, 1)) and beat >= 95
    print(f"\n{lab}: {'HELD UP' if held else 'did not hold up'} | kept {t.keep.sum()} at {t.R[t.keep].mean():+.3f}R, removed {(~t.keep).sum()} at {t.R[~t.keep].mean():+.3f}R | gap {p[0]:+.3f} / {p[1]:+.3f} | beats {beat:.0f}% of random splits\n   by rule", {n: [round(x, 3) for x in v] for n, v in by.items()}, '| removed n', t[~t.keep].groupby('rule').size().to_dict())
t = T[(T.year >= 2009) & has[T.j]]; judge('NEWS (2009 on)', t, ~recent[t.s, t.j]); judge('QUIET', T, quiet[T.s, T.j]); judge('INDEX', T, idx[T.s])
print('\nWIDER STOP: rule, stop, trades, win %, R 2005-15, R 2016-26, % per trade 2005-15, 2016-26, worst trade %')
for n in R3:
    for k in (2.5, 4, 6, 10): g = go(n, k); a = g.year <= 2015; print(f'{n:5s} {k:4} {len(g):5d} {100*(g.R > 0).mean():3.0f}%  {g.R[a].mean():+.3f} {g.R[~a].mean():+.3f}   {g.pct[a].mean():+.2f}% {g.pct[~a].mean():+.2f}%   {g.pct.min():.0f}%')
