"""Night study part K, terms in PROTOCOL_night.md."""
import sys; sys.path.insert(0, '.'); s3 = open('research/stress/night3.py', encoding='utf-8').read(); sys.argv = ['x', 'none']; exec(s3.split("if part == 'D':")[0])
import lib as L2, run as r2run
src = open('quantconnect/qc_new_rules.py', encoding='utf-8').read(); G6 = {}; exec(src.replace('out.append((s, t0,', 'out.append((s, t, t0,'), G6); W = L2.panel('stock'); P = px(F); D = {}
def add(n, score, leave, A, kw): S = score.to_numpy(float).copy(); S[:days.searchsorted(pd.Timestamp('2005-02-01'))] = np.nan; lv = None if leave is None else leave.to_numpy(bool); t = pd.DataFrame(G6['simulate'](P, A.to_numpy(float), G6['order'](S), lv, **kw), columns=['s', 'z', 'a', 'R', 'cost']); D[n] = t[['a', 'z', 'R']]
s, lv, at, kw = rule(F, 'RSI2', *MID['RSI2']); add('RSI2', s, lv, F['atr14'], kw)
F3a = G3['features']({q: W[q] for q in (*PX, 'volume', 'elig', 'mkt')})
for n, (s, x, kw) in G3['rules'](F3a).items(): add(n, s, x, F3a['atr'], kw)
for n, (s, x, a, kw, _) in G['new_rules'](F).items():
    add(n, s, x, .1*F['close']/kw['k']*1. if a == 'pct' else F[a], kw)
b = L2.Bench('stock'); H = dict(b.F); H['mok'] = H['mok'].astype(bool); C2 = pd.read_csv('reports/round2_summary.csv').set_index('fam')
for f in ('F2', 'F7', 'F8'): sc, kw = r2run.rule(H, f, eval(C2.cfg[f])); t = b.run(sc, '2005-02-01', '2026-03-11', **kw); D[f] = pd.DataFrame(dict(a=t.t0.astype(int), z=t.t1.astype(int), R=t.R))
print({n: (len(t), round(t.R.mean(), 3)) for n, t in D.items()}, len(D))
rows = []; ours = ('RSI2', 'DIP', 'STOCH'); every = list(D)
for y in range(2010, 2027):
    d0, d1 = days.searchsorted(pd.Timestamp(f'{y}-01-01')), days.searchsorted(pd.Timestamp(f'{y+1}-01-01')); past = {n: t.R[t.z < d0] for n, t in D.items()}; ok = [n for n in every if len(past[n]) >= 60]; nxt = lambda ns: np.concatenate([D[n].R[(D[n].a >= d0) & (D[n].a < d1)] for n in ns])
    m = sorted(ok, key=lambda n: -past[n].mean())[:3]; t = sorted(ok, key=lambda n: -past[n].mean()/past[n].std()*len(past[n])**.5)[:3]; rows.append((y, m, t, nxt(m), nxt(t), nxt(ours), nxt(every)))
for i, lab in ((3, 'picked by average R'), (4, 'picked by t value'), (5, 'our three'), (6, 'all rules')):
    x = np.concatenate([r[i] for r in rows]); g = [r[i] for r in rows]; rng = np.random.default_rng(1); q = [np.concatenate([g[k] for k in rng.integers(0, len(g), len(g))]).mean() for _ in range(1000)]; print(f'{lab:20s} {len(x)} trades, {x.mean():+.3f}R (80% range {np.percentile(q,10):+.3f} to {np.percentile(q,90):+.3f}), years above 0: {sum(len(v) > 0 and v.mean() > 0 for v in g)}/{len(g)}')
for r in rows: print(r[0], 'by R:', r[1], '| by t:', r[2])
