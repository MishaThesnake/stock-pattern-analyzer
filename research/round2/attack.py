"""Tries to break the families that passed. Nothing here can turn a fail into a pass."""
from run import *
import ast
P = [f for f in ('F1', 'F2', 'F3', 'F4', 'F8', 'F6')]; S = pd.read_csv('reports/round2_summary.csv').set_index('fam'); TR = pd.read_pickle(CACHE/'trades.pkl'); b = Bench('stock'); F = b.F; (a0, z0), (A, Z) = SPAN['stock']; cfg = lambda f: ast.literal_eval(S.cfg[f]); ST = [f for f in P if f != 'F6']
def go(f, el=None, G=None, per=(A, Z), **over): sc, kw = rule(G or F, f, cfg(f)); return b.run(sc if el is None else sc.where(el), *per, **(kw | over))
sh = lambda t: f"{len(t):4d} trades {100*(t.R > 0).mean():3.0f}% {t.R.mean():+.3f}R" if len(t) else 'none'
print('1. SPLITS: dollar volume around NVDA 10:1 (2024-06-10), AAPL 4:1 (2020-08-31)'); dv = F['close']*F['volume']
for n, d in (('NVDA', '2024-06-10'), ('TSLA', '2022-08-25')): k = F['close'].index.get_loc(T(d)); print('  ', n, 'close', F['close'][n].iloc[[k-1, k]].round(2).tolist(), '$bn/day before/after', (dv[n].iloc[k-20:k].mean()/1e9).round(1), (dv[n].iloc[k:k+20].mean()/1e9).round(1))
print('2. SECOND PRICE SOURCE'); 
from falcon import data
L2 = data.stocks_long(); G = {k: F[k].copy() for k in ('open', 'high', 'low', 'close', 'volume')}; used = 0; cor = []
for n in G['close']:
    if n in L2:
        d = L2[n].reindex(G['close'].index); ok = d.close.notna() & G['close'][n].notna()
        if ok.sum() > 500: cor.append(d.close[ok].pct_change().corr(G['close'][n][ok].pct_change())); used += 1
print('   names in both', used, 'daily return correlation median', np.nanmedian(cor).round(4), 'worst', np.nanmin(cor).round(3))
for f in ST:
    t = TR[TR.fam == f]; r = []
    for x in t.itertuples():
        d = L2.get(x.sym)
        if d is None or x.entry_date not in d.index or x.exit_date not in d.index: continue
        r.append((d.open[x.entry_date]/d.open[x.exit_date], F['open'][x.sym][x.entry_date]/F['open'][x.sym][x.exit_date]))
    r = np.array(r); print('  ', f, f'{len(r)} of {len(t)} trades in the other source; entry/exit open ratio differs by more than 1% in', int((abs(r[:, 0]/r[:, 1] - 1) > .01).sum()))
print('3. WHO MAKES THE PROFIT (check years)')
for f in P:
    t = TR[TR.fam == f]; g = t.groupby('sym').R.sum().sort_values(ascending=False); y = t.groupby(t.entry_date.dt.year).R.agg(['sum', 'count']).round(1); print('  ', f, 'total', round(t.R.sum(), 1), 'top names', g.head(5).round(1).to_dict(), '| by year', dict(zip(y.index, y['sum'])))
print('4. WITHOUT NAMES (rule re-run, so the slots refill)'); top = TR[TR.fam.isin(ST)].groupby('sym').R.sum().sort_values(ascending=False).index[:5]; print('   removed:', list(top))
for f in ST:
    e1 = F['elig'].copy(); e1[[n for n in ('NVDA', 'TSLA') if n in e1]] = False; e5 = F['elig'].copy(); e5[list(top)] = False; print('  ', f, 'all', sh(go(f)), '| no NVDA/TSLA', sh(go(f, e1)), '| without the five best', sh(go(f, e5)))
print('5. BETTER THAN SIMPLY BUYING LEADERS? random days among members with rank >= .7, above 50-day > 200-day, market filter on, same exits'); lead = (F['rs'] >= .7) & (F['close'] > F['ma50']) & (F['ma50'] > F['ma200']) & F['elig']; lead = lead.mul(F['mok'], axis=0).astype(bool); rng = np.random.default_rng(5)
for f in ST:
    sc, kw = rule(F, f, cfg(f)); x = go(f).R.mean(); i, j = b.span(A, Z); n = int(np.isfinite(sc.to_numpy(float)[i:j+1]).sum()); idx = np.argwhere(lead.to_numpy()[i:j+1]); m = []
    for _ in range(200): R = np.full(b.el.shape, np.nan); q = idx[rng.choice(len(idx), min(n, len(idx)), replace=False)]; R[q[:, 0]+i, q[:, 1]] = rng.random(len(q)); m.append(b.run(R, A, Z, **kw).R.mean())
    print('  ', f, f'{x:+.3f}R vs random leaders {np.mean(m):+.3f}R, share of random accounts at least as good {np.mean(np.array(m) >= x):.0%}')
print('6. OVERLAP: same stock held by two families at once, and weekly correlation'); W = pd.DataFrame({f: TR[TR.fam == f].set_index('exit_date').R.resample('W').sum() for f in P}).fillna(0); print(W.corr().round(2).to_string())
print('7. FTMO-LISTED ONLY (today\'s list, so hindsight in the past; but this is what can be traded)'); ft = set(data.ftmo_stocks(L2).values()); el = F['elig'].copy(); el[[c for c in el if c not in ft]] = False; print('   FTMO names in the group today:', [c for c in el if el[c].iloc[-1]])
for f in ST: print('  ', f, 'FTMO', sh(go(f, el)), '| the rest', sh(go(f, F['elig'] & ~el)))
print('8. 1990s-STYLE HALVES'); 
for f in ST: print('  ', f, *(f'{a[:4]}-{z[:4]}: {sh(go(f, per=(a, z)))} |' for a, z in (('2005-02-01', '2009-12-31'), ('2010-01-01', '2015-12-31'), ('2016-01-01', '2019-12-31'), ('2020-01-01', '2022-12-31'), ('2023-01-01', '2026-03-11'))))
