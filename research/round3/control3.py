"""The control of G2 (any growth: first session after a report closes 2%+ up), looked at AFTER the results. So it is a second candidate chosen with hindsight, not a round 3 pass."""
from attack3 import *
b = bench('G2'); out = {}
for nm, ctl in (('G2', False), ('any growth', True)):
    sc, kw = rule(b.F, 'G2', CFG, ctl); print('\n' + nm); show(' build years', b.run(sc, *SPAN['G2'][0], **kw)); t = b.run(sc, *SP, **kw); show(' check years', t); out[nm] = t; rng = np.random.default_rng(7)
    for m, w in ((True, 'same days'), (False, 'shuffled days')): r = np.array([b.random(sc, *SP, rng, m, **kw).R.mean() for _ in range(200)]); print(f'  random, {w}: {r.mean():+.3f}R, as good {np.mean(r >= t.R.mean()):.1%}')
    print('  doubled spread and commission', round((t.R - t.cost).mean(), 3), '| by year', t.groupby(t.entry_date.dt.year).R.mean().round(2).to_dict()); mid = bench('G2', 'mid') if nm == 'G2' else mid; s, q = rule(mid.F, 'G2', CFG, ctl); show(' stocks ranked 51-200', mid.run(s, *SP, **q))
    ok = pd.DataFrame(np.tile(b.F['close'].columns.isin(list(FT)), (len(sc), 1)), sc.index, sc.columns); show(' FTMO shares', b.run(sc.where(ok), *SP, **kw))
M = pd.concat([out['any growth'].assign(fam='any'), pd.read_pickle(CACHE/'trades.pkl').query("fam in ('F1','F3','F4','F8')")]); M = M[M.entry_date >= '2017']; print('\ncorrelation of "any growth"', M.groupby([M.exit_date.dt.to_period('M'), 'fam']).R.sum().unstack().fillna(0).corr()['any'].round(2).to_dict())
import last_look; P = last_look.long_panel(); n = Bench3('stock', P, (.07, .022)); n.F = more(n.F) | earnings(n.F); s, q = rule(n.F, 'G2', CFG, True); show('LAST LOOK any growth, 12 Mar-18 Dec 2026 (reports to 4 Sep)', n.run(s, '2026-03-11', '2026-12-18', **q))
x = out['G2'].merge(rebuild(), on=['sym', 'entry_date'], how='left', suffixes=('', '2')); print('\nnot matched:', x[x.R2.isna()][['sym', 'entry_date', 'exit_date', 'R']].to_string())
