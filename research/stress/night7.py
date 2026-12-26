"""How many closed trades tell a real edge from none? Whole half-years of the best three's 5-place trades are redrawn, so trades that fall together stay together. Description only."""
import sys; sys.path.insert(0, '.'); s3 = open('research/stress/night3.py', encoding='utf-8').read(); sys.argv = ['x', 'none']; exec(s3.split("if part == 'D':")[0])
T, *_ = account(5, '2005-02-01', '2026-03-11'); T = T.sort_values('a'); R = T.R.to_numpy(); m = R.mean(); wk = pd.Series(days[T.a]).dt.to_period('W').astype(str); G_ = [g.to_numpy() for _, g in pd.Series(R).groupby(wk.to_numpy())]; rng = np.random.default_rng(3); print(len(R), 'trades', round(m, 3), 'R, sd', round(R.std(), 2), ', a week', round(len(R)/21.1/52.18, 2))
def sim(n, e): out = np.empty(6000); 
def avg(n, B=6000):
    out = np.empty(B)
    for i in range(B):
        x = []; k = 0
        while k < n: g = G_[rng.integers(len(G_))]; x.append(g); k += len(g)
        out[i] = np.concatenate(x)[:n].mean()
    return out - m
print('trades | no edge but average above 0 | no edge but above +0.10R | real 0.07R edge yet below 0 | real 0.11R edge yet below 0')
for n in (30, 60, 100, 200, 400, 800): z = avg(n); print(f'{n:5d} ({n/(len(R)/21.1/12):.0f} months) | {100*(z > 0).mean():.0f}% | {100*(z > .1).mean():.0f}% | {100*(z + .07 < 0).mean():.0f}% | {100*(z + .11 < 0).mean():.0f}%')
