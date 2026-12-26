"""Munger: the case against the 70% candidate (DIP + STOCH, sell 2/3 at +0.3R). Prints only."""
s = open('research/stress/win70_acct.py', encoding='utf-8').read(); exec(s[:s.rindex("if __name__ == '__main__':")])
both = [('DIP', DIPV), ('STOCH', PULV)]
rng = np.random.default_rng(11); N = 10000
T = {'05-15': account(both, A, B), '16-26': account(both, B, Z)}; T['05-26'] = pd.concat([T['05-15'], T['16-26']])
mon = lambda t: pd.DatetimeIndex(t.day).to_period('M')
def months(a, z): return pd.period_range(a, z, freq='M')
SPAN = {'05-15': months(A, '2015-12'), '16-26': months(B, Z), '05-26': months(A, Z)}
def sums(t, v, U): g = pd.Series(v, index=mon(t)).groupby(level=0); return g.sum().reindex(U, fill_value=0).to_numpy(), g.size().reindex(U, fill_value=0).to_numpy()
def boot(t, v, U, q=None):
    a, n = sums(t, v, U); q = rng.integers(0, len(U), (N, len(U))) if q is None else q; return a[q].sum(1)/n[q].sum(1)
pc = lambda x: np.percentile(x, [2.5, 10, 50, 90, 97.5])
print('== month-block redraws (pctiles 2.5,10,50,90,97.5)')
for k, t in T.items():
    U = SPAN[k]; w = boot(t, (t.R > 0).to_numpy()*100., U); r = boot(t, t.R.to_numpy(), U)
    print(k, len(t), f'win {100*(t.R>0).mean():.1f}', np.round(pc(w), 1), f'P(<70)={100*(w<70).mean():.0f}%', f'| R {t.R.mean():+.3f}', np.round(pc(r), 3), f'P(R<=0)={100*(r<=0).mean():.1f}%')
print('== year by year (entry year): n, win%, total R')
t = T['05-26']; y = t.groupby(pd.DatetimeIndex(t.day).year).R.agg(n='size', win=lambda x: 100*(x > 0).mean(), R='sum')
print(y.round(1).to_string())
for k, t in T.items():
    g = t.groupby(pd.DatetimeIndex(t.day).year).R; ys = g.sum(); tot = t.R.sum(); so = np.sort(t.R.to_numpy())[::-1]; nwin = g.apply(lambda x: (x > 0).mean())
    ms = t.groupby(mon(t)).R.sum().sort_values(ascending=False)
    print(f'{k}: total {tot:.1f}R; losing years {(ys<0).sum()} of {len(ys)}; years under 70% wins {(nwin<.7).sum()}; best5 {so[:5].sum():.1f}R ({100*so[:5].sum()/tot:.0f}%), best10 {so[:10].sum():.1f}R ({100*so[:10].sum()/tot:.0f}%); without best10 mean {so[10:].mean():+.3f}; best year {ys.idxmax()} {ys.max():.1f}R ({100*ys.max()/tot:.0f}%); without it {t[pd.DatetimeIndex(t.day).year!=ys.idxmax()].R.mean():+.3f}; best 5 months {ms[:5].sum():.1f}R')
print('== clustering 2016-26')
t = T['16-26']
for n in ('DIP', 'STOCH'):
    d = t[t.n == n]; c = d.groupby('day').size(); m = d.groupby(mon(d)).size().sort_values(ascending=False); U = SPAN['16-26']
    w = boot(d, (d.R > 0).to_numpy()*100., U); r = boot(d, d.R.to_numpy(), U)
    a, k = sums(d, d.R.to_numpy(), U); se_iid = d.R.std()/np.sqrt(len(d))
    print(f'{n}: {len(d)} trades on {len(c)} days in {len(m)} months of {len(U)}; on days with 3+ trades {100*c[c>=3].sum()/len(d):.0f}%; top 10 months hold {100*m[:10].sum()/len(d):.0f}%; win 80% {np.round(pc(w)[[1,3]],1)} R 95% {np.round(pc(r)[[0,4]],3)}; design effect {(r.std()/se_iid)**2:.1f} -> ~{len(d)/(r.std()/se_iid)**2:.0f} independent; 2016-26 R {d.R.mean():+.3f} win {100*(d.R>0).mean():.1f}')
wk = pd.DatetimeIndex(t.day).to_period('W'); allw = (pd.Timestamp(Z)-pd.Timestamp(B)).days/7; ms = pd.Series(1, index=pd.DatetimeIndex(t.day)).resample('MS').size()
u = np.sort(pd.DatetimeIndex(t.day).unique()); print(f'weeks with no trade {100*(1-wk.nunique()/allw):.0f}%, longest gap {np.diff(u).max().astype("timedelta64[D]")}, years under 52 trades: {(t.groupby(pd.DatetimeIndex(t.day).year).size()<52).sum()}')
print('== same entries, own exits (paired)')
for k, t in T.items():
    own = np.full(len(t), np.nan)
    for n in ('DIP', 'STOCH'):
        m = (t.n == n).to_numpy(); R, _, _ = W.run(n, None, t.s.to_numpy()[m].astype(np.int64), t.j.to_numpy()[m].astype(np.int64)); own[m] = R
    d = own - t.R.to_numpy(); ok = np.isfinite(d); b = boot(t[ok], d[ok], SPAN[k])
    print(f'{k}: runner {t.R.mean():+.3f}, own {np.nanmean(own):+.3f} ({100*(own[ok]>0).mean():.0f}% wins), given up {d[ok].mean():+.3f} 95% {np.round(pc(b)[[0,4]],3)}, P(own better)={100*(b>0).mean():.0f}%')
print('== random uptrend entries, same exits (FTMO shares)')
for k, (a, z) in {'05-15': (A, B), '16-26': (B, Z)}.items():
    lo, hi = W.days.searchsorted(pd.Timestamp(a)), W.days.searchsorted(pd.Timestamp(z)); S, J = np.nonzero(W.up[lo:hi] & np.asarray(ft)[None, :]); S = S+lo
    for n, v in both:
        R, _, _ = W.run(n, v, S, J); R = R[np.isfinite(R)]; d = T[k][T[k].n == n]
        print(k, n, f'random {100*(R>0).mean():.1f}% {R.mean():+.3f} | ours {100*(d.R>0).mean():.1f}% {d.R.mean():+.3f}')
print('== cost: extra per side over assumption, 2016-26')
t = T['16-26']; o = W.P[0][t.s.to_numpy()+1, t.j.to_numpy()]
rr = np.array([max(float(W.J[r.n][3]['k'])*W.J[r.n][2].to_numpy()[r.s, r.j] if hasattr(W.J[r.n][2], 'to_numpy') else float(W.J[r.n][3]['k'])*W.J[r.n][2][r.s, r.j], .005*W.P[0][r.s+1, r.j]) for r in t.itertuples()])
for ex in (.0005, .0013):
    x = t.R.to_numpy() - 2*ex*o/rr; print(f'+{ex*100:.2f}%: {100*(x>0).mean():.1f}% wins {x.mean():+.3f}R')
print('== fresh shares ranks 51-200, 2005-26 and 2016-26')
M = World(lib.panel('mid'))
for n, v in both:
    for a in (A, B): print(n, a[:4], show(M.table(n, v, a, Z)))
print('== search: best-of-N, 2016-26 FTMO, month redraws')
U = SPAN['16-26']; q = rng.integers(0, len(U), (4000, len(U)))
def tstat(x):
    r = boot(x, x.R.to_numpy(), U, q); return x.R.mean()/r.std(), (r - x.R.mean())/r.std()
single = [tstat(W.table(n, v, B, Z, ft))[1] for n in NAMES for v in VAR]
pairs = [account([('DIP', v), ('STOCH', u_)], B, Z) for v, u_ in zip(VAR, VAR)]
t0 = tstat(T['16-26'])[0]
for lab, L in (('36 same-exit pairs', [tstat(p)[1] for p in pairs]), ('180 versions', single)):
    mx = np.max(np.array(L), axis=0); print(f'{lab}: our t={t0:.2f}; chance the best of them reaches it with no edge = {100*(mx >= t0).mean():.0f}%; needed for 5%: t={np.percentile(mx,95):.2f}')
pw = [(100*(p.R > 0).mean(), p.R.mean()) for p in pairs]
for k, (a, z) in {'05-15': (A, B), '16-26': (B, Z)}.items():
    pp = [account([('DIP', v), ('STOCH', v)], a, z) for v in VAR]; print(k, f'same-exit pairs with 70%+ wins: {sum((p.R>0).mean()>=.7 for p in pp)} of 36; median R {np.median([p.R.mean() for p in pp]):+.3f}; max {max(p.R.mean() for p in pp):+.3f}')
