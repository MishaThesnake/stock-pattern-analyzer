"""Claimed improvements M1 (market above its 200-day average) on A1, T5, A2 crypto; M4 on B1 metal. Is the gain more than a filter that switches on and off at random would give? Also corrected alpha (index after the same financing)."""
from common import *
import os; os.chdir(ROOT)
import world, judge as J
HERE = pathlib.Path(__file__).parent; C = pd.read_csv('reports/validation/changes.csv'); print('changes tested', len(C), '| marked better', int((C.better == True).sum()), '| better AND above zero in both halves', int(((C.better == True) & (C.h1 > 0) & (C.h2 > 0)).sum())); print('of the marked ones: M1', int(((C.better == True) & (C.change == 'M1')).sum()), 'of', int((C.change == 'M1').sum())); rows = []
def judged(v, b, h):
    mo = sorted(set(b.entry_date.dt.to_period('M')) | set(v.entry_date.dt.to_period('M'))); ag = lambda t: t.groupby(t.entry_date.dt.to_period('M')).R.agg(['sum', 'count']).reindex(mo).fillna(0).to_numpy(); a, c = ag(v), ag(b); ix = np.random.default_rng(5).integers(0, len(mo), (1500, len(mo))); x, y = a[ix].sum(1), c[ix].sum(1); w = np.mean(x[:, 0]/np.maximum(x[:, 1], 1) > y[:, 0]/np.maximum(y[:, 1], 1)); e, f = v.entry_date < h, b.entry_date < h; return v.R[e].mean() > b.R[f].mean() and v.R[~e].mean() > b.R[~f].mean() and w >= .9
for i, c in (('A1', 'stock'), ('T5', 'stock'), ('A2', 'crypto'), ('A2', 'stock')):
    b = trades(i, c); line = world.load(c)[1]; up = (line > line.rolling(200).mean()).where(line.rolling(200).mean().notna()).dropna().astype(bool); sigd = up.index[np.maximum(up.index.searchsorted(b.entry_date) - 1, 0)]; h = T(world.HALF[c]); on = up[sigd].to_numpy(); real = b[on]; off = b[~on]; U = up.to_numpy(); pos = up.index.get_indexer(sigd); rng = np.random.default_rng(6); g, ok = [], []
    for _ in range(1000):
        s = rng.integers(60, len(U) - 60); k = np.roll(U, s)[pos]
        if k.sum() < 20 or (~k).sum() < 5: continue
        g.append(b.R[k].mean() - b.R.mean()); len(ok) < 300 and ok.append(judged(b[k], b, h))
    gain = real.R.mean() - b.R.mean(); y = off.entry_date.dt.year
    rows.append(dict(id=i, cls=c, base=b.R.mean(), kept_n=len(real), kept=real.R.mean(), blocked_n=len(off), blocked=off.R.mean(), gain=gain, luck_p=np.mean(np.array(g) >= gain), random_filter_marked_better=np.mean(ok), total_base=b.R.sum(), total_kept=real.R.sum(), blocked_months=off.entry_date.dt.to_period('M').nunique(), blocked_2008_2009_2022=((y == 2008) | (y == 2009) | (y == 2022)).mean() if len(off) else np.nan))
show(pd.DataFrame(rows)); pd.DataFrame(rows).round(4).to_csv(HERE/'out_m1.csv', index=False)
print('\nAlpha against the index held with the SAME financing (0.022% or 0.026% a night), 1% risk a trade'); from falcon import data; J_ = pickle.load(open(VAL/'judged.pkl', 'rb')); rows = []
def alpha(r, f, B=4000):
    d = pd.concat([r, f], axis=1).dropna(); d.columns = ['r', 'f']; m = d.index.to_period('M'); G = d.assign(rf=d.r*d.f, ff=d.f**2, n=1).groupby(m)[['r', 'f', 'rf', 'ff', 'n']].sum().to_numpy(); s = np.r_[G.sum(0)[None], G[np.random.default_rng(3).integers(0, len(G), (B, len(G)))].sum(1)]; n = s[:, 4]; mr, mf = s[:, 0]/n, s[:, 1]/n; be = (s[:, 2]/n - mr*mf)/(s[:, 3]/n - mf**2); a = 25200*(mr - be*mf); return a[0], *np.percentile(a[1:], (5, 95)), np.mean(a[1:] <= 0), be[0]
fin = lambda x, night: x - night*pd.Series(x.index, x.index).diff().dt.days; nd = ndx().close.pct_change(); P = pd.read_pickle(ROOT/'data/cache/r2/stock.pkl'); ew = P['close'].pct_change(fill_method=None).where(P['elig'].shift().fillna(False).astype(bool)).mean(axis=1).fillna(0); W = data.stooq(); met = pd.concat([W[s].close.pct_change() for s in world.FT_METAL], axis=1).mean(axis=1); up = P['mkt'] > P['mkt'].rolling(200).mean(); tim = ew.where(up.shift().fillna(False).astype(bool), 0)
for i, c in CAND + [('A2', 'stock')]:
    r = J_[i, c]['r']
    for nm, f in ((('Nasdaq 100', fin(nd, .00022)), ('the 50 shares, equal', fin(ew, .00022)), ('the 50 shares, only when the market filter is on', fin(tim, .00022).where(up.shift().fillna(False).astype(bool), 0))) if c == 'stock' else (('3 metals, equal', fin(met, .00026)),)): f = f.reindex(r.index); a, lo, hi, p, be = alpha(r, f); rows.append(dict(id=i, cls=c, versus=nm, own_sharpe=r.mean()/r.std()*252**.5, hold_sharpe=f.mean()/f.std()*252**.5, beta=be, alpha_pct_a_year=a, lo90=lo, hi90=hi, p=p))
show(pd.DataFrame(rows)); pd.DataFrame(rows).round(4).to_csv(HERE/'out_alpha.csv', index=False)
