"""Bernal: can the DIP+STOCH 70% version be traded by hand? Execution errors, then the worst and best trades."""
s = open('research/stress/win70_acct.py', encoding='utf-8').read(); exec(s[:s.rindex("if __name__ == '__main__':")])

def path(t, j, O, H, L, C, N, a, LV, k, hold, trail, WE, x=.3, f=2/3, delay=0, weekly=False, slip_in=0., slip_tp=0.):
    """same steps as win70.sim (lim=0, runner), plus the errors and a record of how it ended"""
    T = len(N); o = O[t, j]
    if not o > 0 or not a > 0 or k*a >= .5*o: return None
    o *= 1 + slip_in; r = max(k*a, .005*o); stop = o - r; e = t; left = 1.; tot = 0.; top = o; go = False; last = o; ld = t; bars = 0; d = t
    pend = None; why = 'data end'; mfe = 0.; mae = 0.; sale = None; lvl = stop
    while d < T:
        c = C[d, j]
        if c != c:
            if N[d] - N[ld] > 10: px = last; why = 'data gap'; break
            d += 1; continue
        lvl = stop
        if go: px = O[d, j]; why = 'planned exit'; break
        if L[d, j] <= stop:
            px = stop if d == t else min(O[d, j], stop); why = 'gap through stop' if d > t and O[d, j] < stop else 'stop'; break
        if left == 1. and not (d == t and False) and H[d, j] >= o + x*r:
            q = max(o + x*r, O[d, j])*(1 - slip_tp); tot += f*(q - o - SIDE*(q + o) - NIGHT*o*(N[d] - N[e]))/r; left -= f; sale = d; pend = d + delay
        bars += 1; last = c; ld = d; top = max(top, last); mfe = max(mfe, (H[d, j] - o)/r); mae = min(mae, (L[d, j] - o)/r)
        if left == 1.: go = bars >= hold or LV[d, j]
        else:
            if d >= pend:
                stop = max(stop, o)
                if trail > 0 and (not weekly or WE[d]): stop = max(stop, top - trail*a)
            go = bars >= 60
        d += 1
    else: px = last; d = T - 1
    y = (px - o - SIDE*(px + o) - NIGHT*o*(N[d] - N[e]))/r
    return dict(R=tot + left*y, Z=d, RR=y if left < 1 else np.nan, why=why, o=o, r=r, px=px, stop=lvl, sale=sale, mfe=mfe, mae=mae)

P = W.P; wk = W.days.to_period('W'); WE = np.r_[wk[1:] != wk[:-1], True]
RULES = (('DIP', DIPV), ('STOCH', PULV))
def signals_of(n, a, z):
    sg = W.J[n][0]; lo, hi = W.days.searchsorted(pd.Timestamp(a)), W.days.searchsorted(pd.Timestamp(z)); S, J = np.nonzero(np.isfinite(sg[lo:hi])); S = S + lo; m = ft[J]; S, J = S[m], J[m]
    o = np.lexsort((-sg[S, J], S)); return S[o], J[o], sg[S, J][o]
def outcomes(n, v, S, J, **kw):
    _, lv, at, k = W.J[n]; out = []
    for s_, j in zip(S, J):
        t = s_ + 1; p = path(t, j, *P, W.N, at[t-1, j], lv, k['k'], k['hold'], v[2], WE, **kw) if t < len(W.days) else None
        out.append(p)
    return out
def build(a, z, **kw):
    D = {}
    for n, v in RULES:
        S, J, raw = signals_of(n, a, z); D[n] = (S, J, raw, outcomes(n, v, S, J, **kw), W.J[n][3]['per'])
    return D
def run(D, rng=None, miss=0., cap=5):
    rows = []
    for n, (S, J, raw, out, per) in D.items():
        busy = {}; cnt = {}; skip = rng.random(len(S)) < miss if miss else np.zeros(len(S), bool)
        for i in range(len(S)):
            d, j, p = S[i], J[i], out[i]
            if skip[i] or p is None or cnt.get(d, 0) >= per or busy.get(j, -1) >= d + 1: continue
            cnt[d] = cnt.get(d, 0) + 1; busy[j] = p['Z']; rows.append((d, raw[i], j, n, p))
    rows.sort(key=lambda q: (q[0], -q[1])); held = []; out = []
    for d, raw, j, n, p in rows:
        held = [h for h in held if h[0] >= d + 1]
        if len(held) >= cap or any(h[1] == j for h in held): continue
        held.append((p['Z'], j)); out.append(dict(n=n, s=d, j=j, **p))
    return pd.DataFrame(out)
def stats(t, a, z): return np.array([len(t)/((pd.Timestamp(z) - pd.Timestamp(a)).days/7), 100*(t.R > 0).mean(), t.R.mean(), 100*(t.RR >= 2).mean(), t.R.sum()/((pd.Timestamp(z) - pd.Timestamp(a)).days/365.25)])
TESTS = [('as planned', {}, 0.), ('stop to entry 1 day late', dict(delay=1), 0.), ('stop to entry 2 days late', dict(delay=2), 0.), ('trail only weekly', dict(weekly=True), 0.),
         ('entry 0.25% worse', dict(slip_in=.0025), 0.), ('first sale 0.1% worse', dict(slip_tp=.001), 0.), ('miss 1 in 5 (200 draws)', {}, .2),
         ('all errors (1 day late)', dict(delay=1, weekly=True, slip_in=.0025, slip_tp=.001), .2)]
if __name__ == '__main__':
    PER = ((A, B), (B, Z))
    print('test | period | trades/wk, win%, avg R, runner2R+%, R a year | win range and R range over draws')
    for lab, kw, miss in TESTS:
        for a, z in PER:
            D = build(a, z, **kw); rng = np.random.default_rng(11)
            X = np.array([stats(run(D, rng, miss), a, z) for _ in range(200)]) if miss else stats(run(D), a, z)[None]
            m = X.mean(0); extra = f' | 5-95% win {np.percentile(X[:,1],5):.1f}-{np.percentile(X[:,1],95):.1f}, R {np.percentile(X[:,2],5):+.3f}..{np.percentile(X[:,2],95):+.3f}, draws with 70%+ {100*(X[:,1]>=70).mean():.0f}%' if miss else ''
            print(f'{lab:26s}{a[:4]} {m[0]:.2f} {m[1]:.1f} {m[2]:+.3f} {m[3]:.1f} {m[4]:+.1f}{extra}', flush=True)
    T = pd.concat([run(build(a, z)) for a, z in PER], ignore_index=True)
    print('check vs win70_acct:', [ (len(t), round(100*(t.R>0).mean(),1), round(t.R.mean(),3)) for t in (account(RULES, a, z) for a, z in PER)])
    C = P[3]; O = P[0]
    T['share'] = W.nm[T.j]; T['in'] = [str(W.days[s+1].date()) for s in T.s]; T['out'] = [str(W.days[z].date()) for z in T.Z]; T['days'] = T.Z - T.s
    T['gap%'] = [100*(O[r.Z, r.j]/pd.Series(C[:r.Z, r.j]).dropna().iloc[-1] - 1) if r.Z > r.s+1 else np.nan for r in T.itertuples()]
    T['sold'] = T.sale.notna(); T['fill_day'] = T.Z == T.s + 1
    cols = ['in', 'share', 'n', 'out', 'days', 'R', 'why', 'sold', 'fill_day', 'gap%', 'mfe', 'mae']
    pd.set_option('display.width', 250)
    for lab, t in (('10 WORST', T.nsmallest(10, 'R')), ('10 BEST', T.nlargest(10, 'R'))):
        print('\n' + lab); print(t[cols].to_string(index=False, float_format=lambda v: f'{v:.2f}'))
        for r in t.itertuples():
            prev = C[r.s, r.j]; ent = O[r.s+1, r.j]
            print(f'   {r.share} {r[0] if False else ""}entry {ent:.2f} (gap at entry {100*(ent/prev-1):+.1f}%), 1R = {100*r.r/r.o:.1f}% of price, stop {r.stop:.2f}, exit {r.px:.2f}, exit-day open {O[r.Z, r.j]:.2f}, move {100*(r.px/r.o-1):+.1f}%, 20d after exit {100*(C[min(r.Z+20, len(C)-1), r.j]/r.px-1):+.1f}%')
    L_ = T[T.R <= 0]; print(f'\nall {len(T)} trades, {len(L_)} losses by exit:'); print(L_.groupby('why').R.agg(['count', 'mean', 'sum']).to_string())
    print('losses worse than -1.2R:', int((T.R < -1.2).sum()), '| fill-day stops:', int(((T.fill_day) & (T.R < 0)).sum()), '| wins where first sale happened:', int(((T.R > 0) & T.sold).sum()), 'of', int((T.R > 0).sum()), '| sold on fill day', int((T.sale == T.s+1).sum()))
    pd_ = T.groupby('s').size(); print('entry days', len(pd_), 'entries per entry day', pd_.value_counts().sort_index().to_dict(), '| share of trades opened in 3+ batches', round(100*pd_[pd_ >= 3].sum()/len(T)))
    print('median 1R % price', round(100*(T.r/T.o).median(), 1), '| by rule', T.groupby('n').size().to_dict())
    print('top 10 best share of total R', round(T.nlargest(10, 'R').R.sum(), 1), 'of', round(T.R.sum(), 1), '| 10 worst', round(T.nsmallest(10, 'R').R.sum(), 1))
