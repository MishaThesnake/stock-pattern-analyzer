"""The exact opposite of every past trade: same entry and exit moments, other direction, costs paid again. Gross result g = R + costs, so the opposite earns -g - costs.
Overnight cost is charged to both sides. 90% range from resampling whole weeks. Writes reports/validation/opposite.csv."""
import glob, pathlib, pickle, numpy as np, pandas as pd
NIGHT = dict(stock=.0220, wide=.0220, crypto=.0822, btc=.0822, metal=.026, index=.026)
if __name__ == '__main__':
    rows = []
    for f in sorted(glob.glob('data/cache/val/AB_*.pkl') + glob.glob('data/cache/val/RS_*.pkl')):
        q = pickle.load(open(f, 'rb')); t = q['base']; cls = q['cls']
        if len(t) < 30: continue
        t = t[np.isfinite(t.R)]; days = (pd.to_datetime(t.exit_date) - pd.to_datetime(t.entry_date)).dt.days.clip(lower=0)
        night = (NIGHT[cls]/100*days*t.e/t.r) if cls in NIGHT and {'e', 'r'} <= set(t) else 0*t.R; c = t.cost + night; g = t.R + c; o = -g - c; d = pd.to_datetime(t.entry_date); wk = d.dt.to_period('W').astype(str); w = pd.DataFrame(dict(o=o.values, w=wk.values)).groupby('w').o.agg(['sum', 'count']).values
        rng = np.random.default_rng(1); i = rng.integers(0, len(w), (1000, len(w))); b = w[i, 0].sum(1)/w[i, 1].sum(1); mid = d.sort_values().iloc[len(d)//2]
        rows.append(dict(id=q['strategy'], name=q.get('name', ''), cls=cls, trades=len(t), win=100*(t.R > 0).mean(), R=t.R.mean(), opp_win=100*(o > 0).mean(), opp_free=-g.mean(), opp_R=o.mean(), lo90=np.percentile(b, 5), hi90=np.percentile(b, 95), p=(b <= 0).mean(), h1=o[d < mid].mean(), h2=o[d >= mid].mean(), cost=c.mean()))
    D = pd.DataFrame(rows); F = pd.read_csv('reports/validation/final.csv')[['id', 'cls', 'name']].rename(columns=dict(name='nm')); D = D.merge(F.drop_duplicates(['id', 'cls']), how='left', on=['id', 'cls']); D['name'] = D.nm.fillna(D.name); D = D.drop(columns='nm').sort_values('opp_R', ascending=False); D.round(4).to_csv('reports/validation/opposite.csv', index=False)
    pd.set_option('display.width', 250); print(D.round(3).to_string(index=False)); print(len(D), 'tests; original above 0:', (D.R > 0).sum(), '| opposite above 0:', (D.opp_R > 0).sum(), '| both lose:', ((D.R <= 0) & (D.opp_R <= 0)).sum(), '| opposite range above 0:', (D.lo90 > 0).sum())
