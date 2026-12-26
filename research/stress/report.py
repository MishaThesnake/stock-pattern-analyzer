"""Judges the ten methods by the marks in PROTOCOL.md."""
import pandas as pd, numpy as np
D = 'research/stress/'; R = pd.read_csv(D+'rules10.csv').set_index('rule'); M = pd.read_csv(D+'made_up.csv'); O = pd.read_csv(D+'other.csv', header=0); O.columns = ['grp', 'a', 'b', 'c', 'd', 'e']
w = {k: pd.read_csv(D+f't{k}.csv') for k in (2, 3, 4)}; W = pd.read_csv(D+'worlds.csv')
Z = pd.DataFrame(index=R.index, columns=[f"M{i}" for i in range(2, 11)], dtype=object)
for n in R.index:
    r = R.loc[n]; g = lambda k: w[k][w[k]['rule'] == n].R; ot = {x.grp: float(x.e) for x in O[O.a == n].itertuples()}
    Z.loc[n, 'M2'] = r.M2 >= .95; Z.loc[n, 'M3'] = r.M3a > 0 and r.M3b >= .5; Z.loc[n, 'M4'] = min(ot.values()) > 0; Z.loc[n, 'M5'] = (g(2) < r.R).mean() >= .95; Z.loc[n, 'M6'] = (g(3) > 0).mean() >= .9 and g(3).median() >= r.R/2; Z.loc[n, 'M7'] = (g(4) > 0).mean() >= .9; Z.loc[n, 'M8'] = r.M8 >= .75; Z.loc[n, 'M9'] = r.M9 > 0; Z.loc[n, 'M10'] = r.M10 >= 5
    print(f'{n}: n {r.n} R {r.R:+.3f} | M2 random {r.random:+.3f} beats {r.M2:.1%} | M3 walk {r.M3a:+.3f}, good years {r.M3b:.0%} | M4 {({k: round(v, 3) for k, v in ot.items()})} | M5 scrambled {g(2).mean():+.3f} beats {(g(2) < r.R).mean():.1%} | M6 noise median {g(3).median():+.3f}, above 0 {(g(3) > 0).mean():.0%} | M7 messy median {g(4).median():+.3f}, above 0 {(g(4) > 0).mean():.0%} | M8 {r.M8:.0%} | M9 {r.M9:+.3f} to {r.hi:+.3f} | M10 {r.M10}/7 {r.blocks}')
print(Z.assign(total=Z.astype(int).sum(axis=1)).to_string())
P = pd.DataFrame(dict(real=M.real, M2=M.M2 >= .95, M3=(M.M3a > 0) & (M.M3b >= .5), M8=M.M8 >= .75, M9=M.M9 > 0, M10=M.M10 >= 5))
oth = O[O.a.astype(str).isin(['0', '1'])]; oth = {(g, int(a), int(b)): float(c) for g, a, b, c in oth[['grp', 'a', 'b', 'c']].itertuples(index=False)}
P['M4'] = [min(oth[('51-200', a, i)], oth[('201-500', a, i)]) > 0 for a, i in zip(M.real, M.i)]
def q(k, a, i): return W[(W.kind == k) & (W.real == a) & (W.i == i)].R
P['M5'] = [(q('scramble', a, i) < r).mean() >= .95 for a, i, r in zip(M.real, M.i, M.R)]; P['M6'] = [(q('noise', a, i) > 0).mean() >= .9 and q('noise', a, i).median() >= r/2 for a, i, r in zip(M.real, M.i, M.R)]; P['M7'] = [(q('messy', a, i) > 0).mean() >= .9 for a, i in zip(M.real, M.i)]
print('made-up R', M.groupby('real').agg(R=('R', 'mean'), lo=('R', 'min'), hi=('R', 'max'), n=('n', 'mean')).round(3).to_dict('index'))
c = [f'M{i}' for i in range(2, 11)]; T = pd.DataFrame({'fakes caught': 1 - P[P.real == 0][c].mean(), 'real passed': P[P.real == 1][c].mean()}); T['accuracy'] = T.mean(axis=1); print((100*T).round(0).to_string())
s = P[c].sum(axis=1); print('marks passed, fakes', sorted(s[P.real == 0]), 'real', sorted(s[P.real == 1]))
for k in (['M2', 'M5'], ['M2', 'M5', 'M9'], c): a = P[k].all(axis=1); print(k, 'all: fakes caught', round(100*(1 - a[P.real == 0].mean())), 'real passed', round(100*a[P.real == 1].mean()))
