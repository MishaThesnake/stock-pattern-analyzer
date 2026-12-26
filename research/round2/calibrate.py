"""How often do the pass marks approve nothing, and how often a real edge? Build years only (2005-2015). Random entries on real prices = no skill; a planted edge = the same entries with some losers dropped."""
from lib import *
b = Bench('stock'); F = b.F; print('members a day', F['elig'].sum(axis=1)['2006':].describe()[['min', 'mean', 'max']].to_dict())
for y in ('2006', '2012', '2020'): print(y, list(F['elig'].loc[y].iloc[100][lambda x: x].index))
rng = np.random.default_rng(1); A, Z = '2005-02-01', '2015-12-31'; i, j = b.span(A, Z)
for name, pday, kw in (('swing 10 days, stop 2.5 ATR', .25, dict(k=2.5, hold=10)), ('runner, trail 4 ATR', .25, dict(k=2.5, trail=4.))):
    pool = []
    for _ in range(300):
        S = np.full(b.el.shape, np.nan); d = np.flatnonzero(rng.random(len(b.day)) < pday)
        for q in d: m = np.flatnonzero(b.el[q]); pick = rng.permutation(m)[:2]; S[q, pick] = 1
        pool.append(b.run(S, A, Z, **kw))
    base = np.array([t.R.mean() for t in pool]); print(name, 'trades', int(np.mean([len(t) for t in pool])), 'random avgR', base.mean().round(3), 'sd', base.std().round(3))
    for edge in (0, .05, .1, .15, .2, .3):
        res = []
        for t in pool:
            drop = min(edge/max(1e-9, t.R.mean() - t.R[t.R < 0].mean() + edge), .9) if edge else 0           # dropping this share of all trades, from losers, lifts the mean by about `edge`
            q = t.drop(rng.choice(t.index[t.R < 0], int(drop*len(t)), replace=False)) if edge else t; x = line(q); res.append((x['lo'] > 0, x['R2x'] > 0, (base >= x['R']).mean() < .1, x['less3'] > 0))
        r = np.array(res); print(f'  edge {edge:.2f}: range {r[:,0].mean():.0%} costsx2 {r[:,1].mean():.0%} beats random {r[:,2].mean():.0%} less3 {r[:,3].mean():.0%} ALL {r.all(1).mean():.0%}')
