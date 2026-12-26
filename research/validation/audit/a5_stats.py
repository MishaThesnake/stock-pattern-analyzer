"""Attack 6b, 8, 9: are the statistics right, what would luck give, and is it only market exposure?"""
from common import *
import os; os.chdir(ROOT)
import stats as S, judge as J
from scipy.stats import norm
J_ = pickle.load(open(VAL/'judged.pkl', 'rb')); SUM = pd.read_csv('reports/validation/summary.csv'); key = lambda i, c: f'AB_{i}_{c}' if i[0] in 'AB' else f'RS_{i}'
print('1. CHECKS OF THE STATISTICS CODE ON MADE-UP DATA'); g = np.random.default_rng(1); X0 = pd.DataFrame(g.normal(0, 1, (1100, 27))); X1 = X0.copy(); X1[3] += .15; common_ = g.normal(0, 1, (1100, 1)); X2 = pd.DataFrame(common_ + .3*g.normal(0, 1, (1100, 27)))
def pbo2(M, S_=12):
    from itertools import combinations; B = np.array_split(np.asarray(M), S_); o = []
    for c in combinations(range(S_), S_//2): a = np.concatenate([B[i] for i in c]); b = np.concatenate([B[i] for i in range(S_) if i not in c]); k = np.argmax(a.mean(0)/a.std(0)); q = b.mean(0)/b.std(0); o.append((q < q[k]).sum()/(len(q) - 1) <= .5)
    return np.mean(o)
for nm, x in (('no edge', X0), ('one real setting', X1), ('27 near-copies, no edge', X2)): print(f"   {nm}: PBO builder {S.pbo(x)['pbo']:.0%}, my version {pbo2(x):.0%}; CPCV paths up {int((J.cpcv(x, 2)[0] > 0).sum())}/9")
sr = np.concatenate([S.sharpe(pickle.load(open(p, 'rb'))[1].to_numpy()) for p in sorted(VAL.glob('st1_*.pk'))]); N = len(sr); e = .5772156649; mult = (1 - e)*norm.ppf(1 - 1/N) + e*norm.ppf(1 - 1/(N*np.e))
print(f'\n2. DEFLATED SHARPE: {N} settings, spread of weekly Sharpe {sr.std(ddof=1):.4f} (yearly {sr.std(ddof=1)*52**.5:.2f}), lowest {sr.min()*52**.5:.2f}, highest {sr.max()*52**.5:.2f} a year; the bar is a yearly Sharpe of {sr.std(ddof=1)*mult*52**.5:.2f}')
rows = []; pvals = []
for i, c in CAND + NEAR:
    A, M = pickle.load(open(VAL/f'st1_{key(i, c)}.pk', 'rb')); q = raw(i, c); x = M[q['base_cfg']].to_numpy(); own = S.sharpe(M.to_numpy()); w = np.sqrt(1/len(x))
    pos = sr[sr > -.05]; t = trades(i, c); wk = t.groupby(t.entry_date.dt.to_period('W')).ngroups
    r = dict(id=i, cls=c, yearly_sharpe=float(S.sharpe(x))*52**.5, psr0=S.psr(x), dsr_builder=S.dsr(x, sr, N)[0], dsr_luck_only=S.psr(x, w*mult), dsr_27=S.psr(x, w*((1 - e)*norm.ppf(1 - 1/len(own)) + e*norm.ppf(1 - 1/(len(own)*np.e)))), own_spread=own.std()*52**.5)
    F = 4 if (M.index[-1].end_time - M.index[0].start_time).days/365.25 > 12 else 3
    for nm, an in (('roll', False), ('anch', True)): v, _ = S.walk(M, A, 4, an, F); lo, hi, p = mci(v); r |= {f'wf_{nm}': v.R.mean(), f'lo90_{nm}': lo, f'p_{nm}': p, f'n_{nm}': len(v)}
    r |= dict(n=len(t), entry_weeks=wk, se_iid=t.R.std()/len(t)**.5, se_month=(mci(t, q=(16, 84))[1] - mci(t, q=(16, 84))[0])/2); rows.append(r)
show(pd.DataFrame(rows)); pd.DataFrame(rows).round(4).to_csv(pathlib.Path(__file__).parent/'out_stats.csv', index=False)
print('\n3. MANY TESTS AT ONCE: chance of an average at or below zero (months redrawn 20,000 times), all strategy-class pairs of this run')
for _, s in SUM.iterrows():
    if s.verdict == 'TOO FEW': continue
    q = raw(s.id, s.cls); from engine import account; t = account(q['base']) if s.id in AB else q['base']; pvals.append((s.id, s.cls, t.R.mean(), mci(t, B=20000)[2]))
P = pd.DataFrame(pvals, columns=['id', 'cls', 'R', 'p']).sort_values('p').reset_index(drop=True); m = len(P); P['holm'] = np.minimum(1, np.maximum.accumulate(P.p*(m - np.arange(m)))); P['fdr'] = np.minimum.accumulate((P.p*m/(np.arange(m) + 1))[::-1])[::-1].clip(upper=1); print('   pairs', m); show(P.head(16), 4); P.round(5).to_csv(pathlib.Path(__file__).parent/'out_many.csv', index=False)
print('\n4. HOW OFTEN WOULD A STRATEGY WITH NO EDGE PASS m3, m4, m7 and an 80% range above 0? (its own weekly table with every setting shifted to average zero, weeks redrawn in blocks of 8)')
rng = np.random.default_rng(4); rows = []
for i, c in CAND:
    A, M = pickle.load(open(VAL/f'st1_{key(i, c)}.pk', 'rb')); base = list(M).index(raw(i, c)['base_cfg']); X = M.to_numpy(); X = X - X.mean(0); L = len(X); Y = M.index.year.to_numpy(); ys = range(Y.min() + 4, Y.max() + 1); hit = []
    for _ in range(300):
        ix = ((rng.integers(0, L, -(-L//8))[:, None] + np.arange(8)).ravel()[:L]) % L; Z = X[ix]; cp = (J.cpcv(pd.DataFrame(Z), 2)[0] > 0).sum() >= 8; gr = (Z.mean(0) > 0).mean() >= .75; wf = [sum(Z[Y == y, int(np.argmax(S.sharpe(Z[(Y < y) & ((Y >= y - 4) | an)])))].sum() for y in ys) > 0 for an in (False, True)]; b = Z[:, base]; ci = b.mean() - 1.28*b.std()/L**.5 > 0; hit.append((all(wf), cp, gr, ci, all(wf) and gr and ci))
    h = np.mean(hit, 0); rows.append(dict(id=i, cls=c, m3=h[0], m4=h[1], m7=h[2], range80=h[3], all_but_twin=h[4]))
show(pd.DataFrame(rows)); pd.DataFrame(rows).to_csv(pathlib.Path(__file__).parent/'out_luck.csv', index=False)
print('\n5. AGAINST BUY AND HOLD (daily, 1% risk per trade, builder daily series)'); nd = ndx().close.pct_change(); PAN = pd.read_pickle(ROOT/'data/cache/r2/stock.pkl'); ew = PAN['close'].pct_change(fill_method=None).where(PAN['elig'].shift().fillna(False).astype(bool)).mean(axis=1).fillna(0); from falcon import data; au = data.stooq()['XAUUSD'].close.pct_change(); met = pd.concat([data.stooq()[s].close.pct_change() for s in ('XAUUSD', 'XAGUSD', 'XPTUSD')], axis=1).mean(axis=1); sh = lambda r: r.mean()/r.std()*252**.5; rows = []
def alpha(r, f, B=3000):
    d = pd.concat([r, f], axis=1).dropna(); d.columns = ['r', 'f']; mth = d.index.to_period('M'); G = d.assign(rf=d.r*d.f, ff=d.f**2, n=1).groupby(mth).sum().to_numpy(); k = np.random.default_rng(3).integers(0, len(G), (B, len(G))); s = G[k].sum(1); ab = lambda s: ((s[..., 0]/s[..., 4] - (s[..., 2]/s[..., 4] - s[..., 0]*s[..., 1]/s[..., 4]**2)/(s[..., 3]/s[..., 4] - (s[..., 1]/s[..., 4])**2)*s[..., 1]/s[..., 4])*25200); return ab(G.sum(0)), *np.percentile(ab(s), (5, 95)), (ab(s) <= 0).mean(), d.r.corr(d.f)
R = {}
for i, c in CAND + [('A2', 'stock')]:
    r = J_[i, c]['r']; R[f'{i} {c}'] = r
    for nm, f in ((('Nasdaq 100', nd), ('equal mix of the 50', ew)) if c == 'stock' else (('gold', au), ('equal mix of 3 metals', met))): a, lo, hi, p, cor = alpha(r, f); ff = f.reindex(r.index); rows.append(dict(id=i, cls=c, sharpe=sh(r), versus=nm, hold_sharpe=sh(ff.dropna()), hold_sharpe_after_financing=sh((ff - (.00022 if c == 'stock' else .00026)*365/252).dropna()), corr=cor, alpha_pct_a_year=a, lo90=lo, hi90=hi, p=p))
show(pd.DataFrame(rows)); pd.DataFrame(rows).round(4).to_csv(pathlib.Path(__file__).parent/"out_alpha_unfinanced.csv", index=False)
W = pd.DataFrame({k: v.resample('ME').sum() for k, v in R.items()}).fillna(0); C = W.corr(); print('\n6. monthly correlation'); print(C.round(2).to_string()); st = [k for k in W if 'stock' in k]; ev = np.linalg.eigvalsh(W[[k for k in W if k != 'A2 stock']].corr()); print(f'independent bets among the 8 (participation ratio): {ev.sum()**2/(ev**2).sum():.1f}')
