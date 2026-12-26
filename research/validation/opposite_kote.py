"""SUPERSEDED: these trades include impossible same-day re-entries, see same_day.py and short_live.py. Stress test of the only opposite that made money: shorting crypto when it closes 10% or more under its 25-day average (opposite of the Kotegawa dip). Compared with random shorts in the same coin and year."""
import pickle, numpy as np, pandas as pd
from world import *
from falcon import data
if __name__ == '__main__':
    t = pickle.load(open('data/cache/val/AB_A3_crypto.pkl', 'rb'))['base'].copy(); W = load('crypto', False)[0]; t['n'] = (pd.to_datetime(t.exit_date) - pd.to_datetime(t.entry_date)).dt.days; t['c'] = t.cost + .0822/100*t.n*t.e/t.r; t['o'] = -t.R - 2*t.c; t['y'] = pd.to_datetime(t.entry_date).dt.year; rng = np.random.default_rng(5); tw = np.full((60, len(t)), np.nan); pos = 0
    t = t.sort_values('sym').reset_index(drop=True)
    for s, g in t.groupby('sym', sort=False):
        d = W[s]; o, c = d.open.to_numpy(float), d.close.to_numpy(float); yr = d.index.year.to_numpy(); el = d.elig.to_numpy() if 'elig' in d else np.ones(len(d), bool)
        for i, x in g.iterrows():
            pool = np.flatnonzero((yr == x.y) & el); pool = pool[pool + max(x.n, 1) + 1 < len(o)]
            if len(pool) < 20: continue
            k = rng.choice(pool, 60) + 1; tw[:, i] = -(c[np.minimum(k + max(int(x.n), 1) - 1, len(c) - 1)]/o[k] - 1)*x.e/x.r - x.c
    ok = np.isfinite(tw).all(0); b = tw[:, ok].mean(1); print(f'signals {ok.sum()}: opposite {t.o[ok].mean():+.3f}R, random shorts same coin and year {b.mean():+.3f}R (range {b.min():+.3f} to {b.max():+.3f}), random sets at least as good {np.mean(b >= t.o[ok].mean()):.0%}')
    z = pd.DataFrame(dict(y=t.y[ok], opp=t.o[ok], rnd=tw[:, ok].mean(0))).groupby('y').mean().round(2); print(z.T.to_string())
    f = {r['symbol'] for r in data.ftmo() if r['class'] == 'Crypto'}; a = {v: k for k, v in data.CRYPTO_ALIAS.items()}; F = t.sym.isin(f); print(f'FTMO coins only: {F.sum()} trades, {t.sym[F].nunique()} coins, {t.o[F].mean():+.3f}R, wins {100*(t.o[F] > 0).mean():.0f}%, random {np.nanmean(tw[:, F]):+.3f}R')
    print(t[F].groupby('y').o.agg(['size', 'mean']).round(2).T.to_string()); print('loses more than 1R:', round(100*(t.o < -1.05).mean(), 1), '% worst', round(t.o.min(), 1), 'R')
    # an account: at most 6 trades at once, 1% risk each
    for nm, q in (('all coins', t), ('FTMO coins', t[F])):
        q = q.assign(a=pd.to_datetime(q.entry_date), z=pd.to_datetime(q.exit_date)).sort_values(['a', 'sym']); live = []; e = 1.; hi = 1.; dd = 0.; n = 0; done = []
        for x in q.itertuples():
            for y in sorted([v for v in live if v[0] <= x.a]): e *= 1 + .01*y[1]; hi = max(hi, e); dd = min(dd, e/hi - 1)
            live = [v for v in live if v[0] > x.a]
            if len(live) < 6: live.append((x.z, x.o)); n += 1; done.append(x.o)
        print(nm, f'account: {n} trades, avg {np.mean(done):+.3f}R, total {100*(e-1):+.0f}%, worst drop {100*dd:.0f}% (closed trades only)')
