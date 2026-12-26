"""Sizing and ranking ideas, terms in PROTOCOL_books.md."""
import sys; sys.path.insert(0, '.'); exec(open('research/stress/limits.py', encoding='utf-8').read().split("if __name__ == '__main__'")[0])
from numba import njit
def marks(T):
    """per trade: entry and exit row, and its R at each day's close and low"""
    A, Z, V, W, S = [], [], [], [], [0]; last = {}
    for n, j, a, z, R in T.itertuples(index=False):
        s, lv, at, kw = J[n]; o = O[a, j]
        if kw['lim'] is not None: o = min(o, C[a-1, j] - kw['lim']*at[a-1, j])
        r = max(kw['k']*at[a-1, j], .005*o); c = pd.Series(C[a:z+1, j]).ffill().to_numpy(); l = np.where(np.isfinite(L[a:z+1, j]), L[a:z+1, j], c); f = lambda x: (x - o - SIDE*(x + o) - NIGHT*o*(N[a:z+1] - N[a]))/r; v, w = f(c), np.minimum(f(l), f(c)); v[-1] = w[-1] = R; A.append(a); Z.append(z); V.append(v); W.append(w); S.append(S[-1] + len(v))
    i = np.argsort(A, kind='stable'); V, W = [V[k] for k in i], [W[k] for k in i]; return np.array(A)[i], np.array(Z)[i], np.concatenate(V), np.concatenate(W), np.r_[0, np.cumsum([len(x) for x in V])]
@njit
def play(A, Z, V, W, S, storm, i, end, target, base, cushion, near, half):
    """one step of the challenge from the close of day i: (1 passed, 0 failed, -1 no result by end), day, risk used, trades"""
    k = np.searchsorted(A, i + 1); live = np.empty(200, np.int64); risk = np.empty(200); n = 0; cash = 0.; prev = 0.; used = 0.; m = 0
    for t in range(i + 1, end + 1):
        while k < len(A) and A[k] == t:
            x = base
            if cushion: x *= min(1., max(.25, (10 + prev)/10))
            if near and target - prev <= 2: x *= .5
            if half and storm[t-1]: x *= .5
            live[n] = k; risk[n] = x; n += 1; k += 1; used += x; m += 1
        v = cash; w = cash; q = 0
        for u in range(n):
            g = live[u]; p = S[g] + t - A[g]; v += risk[u]*V[p]; w += risk[u]*W[p]
            if Z[g] == t: cash += risk[u]*V[p]
            else: live[q] = g; risk[q] = risk[u]; q += 1
        n = q
        if w <= -10 or w - prev <= -5: return 0, t, used, m
        if v >= target: return 1, t, used, m
        prev = v
    return -1, end, used, m
@njit
def many(A, Z, V, W, S, storm, a, z, base, cushion, near, half):
    ok = bad = c = 0; used = 0.; m = 0; days = 0
    for i in range(a, z - 504, 5):
        c += 1; end = i + 504; r, d, u, n = play(A, Z, V, W, S, storm, i, end, 10., base, cushion, near, half); used += u; m += n
        if r == 1: r, d, u, n = play(A, Z, V, W, S, storm, d, end, 5., base, cushion, near, half); used += u; m += n; 
        ok += r == 1; bad += r == 0; days += (d - i) if r == 1 else 0
    return 100*ok/c, 100*bad/c, used/max(m, 1), days/max(ok, 1)/21, c
IDEAS = dict(CUSHION=(1, 0, 0), NEAR=(0, 1, 0), BOTH=(1, 1, 0), STORM=(0, 0, 1))
def cell(x):
    lab, a, z, cap = x; ai, zi = days.searchsorted(pd.Timestamp(a)), min(days.searchsorted(pd.Timestamp(z)), len(days) - 1); mk = F['mkt']; storm = (mk.pct_change().rolling(100).std()*252**.5 > .20).to_numpy(); vol = F['close'].pct_change(fill_method=None).rolling(100, min_periods=80).std().to_numpy(float); out = []
    def run(first=None): T, *_ = account(cap, a, z, None, first=first); return T, marks(T)
    T, M = run(); go = lambda M, b, i: many(*M, storm, ai, zi, b, *(bool(q) for q in i)); add = lambda n, r, t: out.append(dict(period=lab, limit=cap, idea=n, passed=r[0], failed=r[1], risk=r[2], months=r[3], starts=r[4], R=t.R.mean(), trades=len(t)))
    add('BASE', go(M, 1., (0, 0, 0)), T)
    for n, i in IDEAS.items(): r = go(M, 1., i); add(n, r, T); add(n + ' twin', go(M, r[2], (0, 0, 0)), T)
    for n, f in (('WILD', vol), ('CALM', -vol)): t, m = run(np.nan_to_num(f, nan=-9)); add(n, go(m, 1., (0, 0, 0)), t)
    q = []
    for s in range(10): t, m = run(np.random.default_rng(s).random(C.shape)); q.append((*go(m, 1., (0, 0, 0)), t.R.mean(), len(t)))
    q = np.array(q); print(lab, cap, 'LOT passes from', q[:, 0].min().round(0), 'to', q[:, 0].max().round(0), '| fails', q[:, 1].min().round(0), 'to', q[:, 1].max().round(0), flush=True); q = q.mean(0); out.append(dict(period=lab, limit=cap, idea='LOT', passed=q[0], failed=q[1], risk=q[2], months=q[3], starts=q[4], R=q[5], trades=q[6])); return out
if __name__ == '__main__':
    if sys.argv[-1] == 'check' or os.environ.get('CHECK'):
        setup(); T, v, w, s = account(5, '2016-01-01', '2026-03-11'); M = marks(T); tot = np.zeros(len(N)); low = np.zeros(len(N)); A, Z, V, W, S = M
        for g in range(len(A)): tot[A[g]:Z[g]+1] += V[S[g]:S[g+1]]; tot[Z[g]+1:] += V[S[g+1]-1]; low[A[g]:Z[g]+1] += W[S[g]:S[g+1]]; low[Z[g]+1:] += V[S[g+1]-1]
        a = days.searchsorted(pd.Timestamp('2016-01-01')); print('daily value matches limits.py, worst gap in R before the last 40 days (trades still open at the end are not in the list):', round(float(np.abs(tot[a:a+len(v)-40] - v[:-39][:len(tot[a:a+len(v)-40])]).max()), 6), '| lows', round(float(np.abs(np.minimum(low, tot)[a:a+len(w)-40] - w[:-39][:len(w)-40]).max()), 6)); sys.exit()
    with Pool(4, setup) as p: D = pd.DataFrame([y for x in p.map(cell, [(l, a, z, c) for l, a, z, f in PER[:2] for c in (3, 5)], chunksize=1) for y in x])
    D.to_csv('research/stress/books.csv', index=False); pd.set_option('display.width', 200); print(D.round(2).to_string(index=False)); P = D.pivot(index=['period', 'limit'], columns='idea', values=['passed', 'failed']); ps, fl = P['passed'], P['failed']
    for n in (*IDEAS, 'WILD', 'CALM'):
        b = (ps[n] > ps.BASE) & (fl[n] <= fl.BASE); s = (fl[n] < fl.BASE) & (ps[n] >= ps.BASE - 3)
        if n in IDEAS: b &= (ps[n] > ps[n + ' twin']) & (fl[n] <= fl[n + ' twin']); s &= fl[n] <= fl[n + ' twin']
        print(n, 'BETTER' if b.all() else 'SAFER' if s.all() else 'not adopted', '| cells better', int(b.sum()), 'safer', int(s.sum()))
