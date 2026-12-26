"""70% wins with a runner, terms in PROTOCOL_win70.md."""
import sys, itertools; sys.path.insert(0, '.'); sys.argv = ['x', 'n']; exec(open('research/stress/run.py', encoding='utf-8').read().split("if __name__")[0])
import lib, paper_r2, time; from numba import njit
SIDE, NIGHT = G['SIDE'], G['NIGHT']; T0 = time.time()
@njit(cache=False)
def sim(S, J, O, H, L, C, N, A, LV, k, lim, hold, x, f, trail, own, runner):
    n = len(S); R = np.full(n, np.nan); Z = np.zeros(n, np.int64); RR = np.full(n, np.nan); T = len(N)
    for i in range(n):
        t, j = S[i] + 1, J[i]
        if t >= T: continue
        o, a = O[t, j], A[t-1, j]
        if not o > 0 or not a > 0 or k*a >= .5*o: continue
        if lim > 0:
            p = C[t-1, j] - lim*a
            if not L[t, j] <= p: continue
            o = min(o, p)
        r = max(k*a, .005*o); stop = o - r; e = t; left = 1.; tot = 0.; top = o; go = False; last = o; ld = t; bars = 0; done = False; d = t
        while d < T:
            if C[d, j] != C[d, j]:
                if N[d] - N[ld] > 10: px = last; done = True
                else: d += 1; continue
            if not done and go:                                   # planned exit at this open
                px = O[d, j]; go = False
                if left == 1. and runner and own and px > o:
                    tot += f*(px - o - SIDE*(px + o) - NIGHT*o*(N[d] - N[e]))/r; left -= f; stop = o
                    if L[d, j] <= stop and d > t: px = stop; done = True
                else: done = True
            elif not done:
                if L[d, j] <= stop: px = stop if d == t else min(O[d, j], stop); done = True
                elif left == 1. and runner and not own and not (d == t and lim > 0) and H[d, j] >= o + x*r:
                    q = max(o + x*r, O[d, j]); tot += f*(q - o - SIDE*(q + o) - NIGHT*o*(N[d] - N[e]))/r; left -= f; stop = o
            if done: break
            bars += 1; last = C[d, j]; ld = d; top = max(top, last)
            if left == 1.: go = bars >= hold or LV[d, j]
            else:
                if trail > 0: stop = max(stop, top - trail*a)
                go = bars >= 60
            d += 1
        if not done: px = last; d = T - 1
        y = (px - o - SIDE*(px + o) - NIGHT*o*(N[d] - N[e]))/r; R[i] = tot + left*y; Z[i] = d
        if left < 1.: RR[i] = y
    return R, Z, RR
VAR = [(x, f, tr, False) for x in (.3, .4, .5, .75, 1.) for f in (.5, 2/3, .8) for tr in (0., 3.)] + [(0., f, tr, True) for f in (.5, 2/3, .8) for tr in (0., 3.)]
class World:
    def __init__(s, W):
        s.F = F = prep(W); s.days = F['close'].index; s.nm = F['close'].columns; s.P = [F[q].to_numpy(float) for q in PX]; s.N = px(F)[3]; s.J = {}
        s.up = (F['elig'] & (F['close'] > F['ma200'])).to_numpy(bool) & F['mok'].to_numpy(bool)[:, None]
        for n in NAMES:
            sg, lv, at, kw = rule(F, n, *MID[n]); s.J[n] = (sg.to_numpy(float), np.zeros(s.P[0].shape, bool) if lv is None else lv.to_numpy(bool), at, kw)
    def run(s, n, v, S, J):
        _, lv, at, kw = s.J[n]; b = v or (0., 0., 0., False)
        return sim(S, J, *s.P, s.N, at, lv, float(kw['k']), float(kw['lim'] or 0), kw['hold'], b[0], b[1], b[2], b[3], v is not None)
    def table(s, n, v, a, z, mask=None):
        """the rule's trades: strongest first, its own daily limit, one per share at a time"""
        sg = s.J[n][0]; lo, hi = s.days.searchsorted(pd.Timestamp(a)), s.days.searchsorted(pd.Timestamp(z)); S, J = np.nonzero(np.isfinite(sg[lo:hi])); S = S + lo
        if mask is not None: m = mask[J]; S, J = S[m], J[m]
        R, Z, RR = s.run(n, v, S, J); raw = sg[S, J]; busy = {}; keep = []; per = {}
        for i in np.lexsort((-raw, S)):
            d, j = S[i], J[i]
            if per.get(d, 0) >= s.J[n][3]['per'] or busy.get(j, -1) >= d + 1 or R[i] != R[i]: continue
            per[d] = per.get(d, 0) + 1; busy[j] = Z[i]; keep.append(i)
        return pd.DataFrame(dict(n=n, s=S[keep], z=Z[keep], j=J[keep], raw=raw[keep], R=R[keep], RR=RR[keep], day=s.days[S[keep]]))
def show(t): return f'{len(t):5d} trades {100*(t.R > 0).mean():3.0f}% wins {t.R.mean():+.3f}R, runner 2R+ {100*(t.RR >= 2).mean():4.1f}%'
if __name__ == '__main__':
    W = World(lib.panel('stock')); ft = W.nm.isin(list(paper_r2.listed())); A, B, Z = '2005-02-01', '2016-01-01', '2026-03-11'
    print('own exits, 2005-15 | 2016-26 (check against the tested simulator)')
    for n in NAMES:
        u = one(W.F, n, *MID[n]); a, b = W.table(n, None, A, B), W.table(n, None, B, Z); print(f'{n:6s}{show(a)} | {show(b)} | tested: {txt(u)}')
    chosen = {}; allv = []
    for n in NAMES:
        for v in VAR: t = W.table(n, v, A, B); allv.append((n, *v, len(t), 100*(t.R > 0).mean(), t.R.mean(), 100*(t.RR >= 2).mean()))
    D = pd.DataFrame(allv, columns=['rule', 'x', 'f', 'trail', 'own', 'n', 'win', 'R', 'run2']); D.to_csv('research/stress/win70.csv', index=False)
    print(f'\n2005-15: {(D.win >= 70).sum()} of {len(D)} versions reach 70% wins, {((D.win >= 70) & (D.R > 0)).sum()} of those make money', f'{time.time()-T0:.0f}s')
    for n in NAMES:
        d = D[(D.rule == n) & (D.win >= 70)]
        if len(d): r = d.sort_values('R').iloc[-1]; chosen[n] = (r.x, r.f, r.trail, bool(r.own))
        print(n, 'best win', round(D[D.rule == n].win.max()), '| chosen', chosen.get(n))
    M = World(lib.panel('mid')); rng = np.random.default_rng(7)
    for n, v in chosen.items():
        print('\n' + n, v); tt = W.table(n, v, A, Z)
        for lab, t in (('2005-15 top 50', W.table(n, v, A, B)), ('2016-26 top 50', W.table(n, v, B, Z)), ('2016-26 FTMO', W.table(n, v, B, Z, ft)), ('2005-26 ranks 51-200', M.table(n, v, A, Z))): print(f'  {lab:21s}{show(t)}')
        lo = W.days.searchsorted(pd.Timestamp(A)); hi = W.days.searchsorted(pd.Timestamp(Z)); S, J = np.nonzero(W.up[lo:hi]); S = S + lo; R, _, RR = W.run(n, v, S, J); ok = np.isfinite(R); R, S = R[ok], S[ok]
        mo = lambda d: d.year*12 + d.month; mt, mr = mo(pd.DatetimeIndex(tt.day)), mo(W.days[S]); U = np.arange(min(mr.min(), mt.min()), max(mr.max(), mt.max()) + 1)
        g = lambda m, r: (np.bincount(m - U[0], r, len(U)), np.bincount(m - U[0], minlength=len(U))); a, b = g(np.asarray(mt), tt.R.to_numpy()), g(np.asarray(mr), R)
        q = rng.integers(0, len(U), (5000, len(U))); df = a[0][q].sum(1)/a[1][q].sum(1) - b[0][q].sum(1)/b[1][q].sum(1)
        print(f'  random, same exits   {len(R)} trades {100*(R > 0).mean():.0f}% wins {R.mean():+.3f}R | ours better in {100*(df > 0).mean():.0f}% of redraws; own exits 2016-26 FTMO {show(W.table(n, None, B, Z, ft))}')
    print(f'{time.time()-T0:.0f}s')
