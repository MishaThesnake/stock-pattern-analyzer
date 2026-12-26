"""Neighbours, harsher fills, random entries, luck range. Uses team_simons.py."""
import sys; sys.path.insert(0, 'research/stress')
from team_simons import *
import paper_r2
W = pd.read_pickle('data/cache/r2/stock.pkl'); D = Data(W); ft = np.isin(D.names, list(paper_r2.listed())); A = SPANS
cell = lambda t: f'{len(t):4d} {100*(t.R > 0).mean():5.1f}% {t.R.mean():+.3f}'
def row(lab, **kw): print(f'{lab:34s}' + ' | '.join(cell(account(D, u, a, z, ft, **kw)) for n, u in SETS for a, z in A))
print(' '*34 + ' | '.join(f'{n} {a[:4]}' for n, u in SETS for a, z in A))
row('base')
for x in (.25, .35, .4): row(f'target {x}R', x=x)
for f in (.5, .6, .75, .8): row(f'sell {f}', f=f)
for x, f in ((.25, .8), (.25, .5), (.4, .5), (.4, .8)): row(f'target {x}, sell {f}', x=x, f=f)
row('cost per side doubled (0.14%)', fee=2*FEE); row('cost per side 0.20%', fee=.002)
row('entry-day target not allowed', entry_day_target=False); row('close < entry on target day = out', be_now=True); row('target must trade 0.14% beyond', slip=.0014); row('all three', entry_day_target=False, be_now=True, slip=.0014)
row('no trail', trail=0.); row('trail 3 ATR both', trail=3.); row('all 50 shares places 99', places=99)
rng = np.random.default_rng(3)
print('\nluck range, months redrawn 4000 times')
for n, u in SETS:
    for a, z in A:
        t = account(D, u, a, z, ft); mo = D.days[t.s].to_period('M'); g = t.assign(w=t.R > 0).groupby(np.asarray(mo.astype(str))).agg(w=('w', 'sum'), R=('R', 'sum'), n=('R', 'size')).to_numpy(float); q = rng.integers(0, len(g), (4000, len(g))); s = g[q].sum(1); wr, m = 100*s[:, 0]/s[:, 2], s[:, 1]/s[:, 2]
        top = t.R.sort_values(); stale = np.array([D.O[i+1, j] == D.C[i, j] for i, j in zip(t.s, t.j)]); st = t.sort_values('z').R.gt(0)
        print(f'{n:11s}{a[:4]} win 90% range {np.percentile(wr, 5):.0f}-{np.percentile(wr, 95):.0f}, R {np.percentile(m, 5):+.3f} to {np.percentile(m, 95):+.3f}, P(R<=0) {100*(m <= 0).mean():.0f}%, P(win<70) {100*(wr < 70).mean():.0f}% | without best 5 trades {top[:-5].mean():+.3f}R | cost {t.cost.mean():.3f}R + swap {(SWAP*t.nights/t.r).mean():.3f}R | open = prior close {100*stale.mean():.1f}%')
print('\nrandom uptrend buys, FTMO shares, same exits')
c = W['close']; up = W['elig'].to_numpy(bool) & (c > c.rolling(200, min_periods=180).mean()).to_numpy() & (W['mkt'] > W['mkt'].rolling(200).mean()).to_numpy()[:, None]; real = D.sig
for q, tr in (('DIP', 3.), ('PULL', 0.)):
    RULES[q]['per'] = 9999
    for a, z in A:
        D.sig = {q: up & (rng.random(up.shape) < .05)}; t = account(D, (q,), a, z, ft, places=9999); h = t["tail"].notna()
        print(f'{q:5s}{a[:4]} {cell(t)}, target reached {100*h.mean():.0f}%')
D.sig = real
