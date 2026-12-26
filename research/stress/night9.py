"""Night study parts M and N, terms in PROTOCOL_night.md."""
import sys, textwrap; sys.path.insert(0, '.'); part = sys.argv[1]; s3 = open('research/stress/night3.py', encoding='utf-8').read(); s4 = open('research/stress/night4.py', encoding='utf-8').read(); sys.argv = ['x', 'none']; exec(s3.split("if part == 'D':")[0].replace("part = sys.argv[1]", "pass")); exec(textwrap.dedent(s4[s4.index("    @njit"):s4.index("    SETS = ")]))
src = open('research/stress/limits.py', encoding='utf-8').read(); src = src[src.index("def account("):src.index("return pd.DataFrame(out, columns=['n', 'j', 'a', 'z', 'R'])")]; k = "                o, A = O[t, j], at[t-1, j]\n"; assert src.count(k) == 1; base_account = account
exec(src.replace(k, "                if HOOK(t, j, held, new): continue\n" + k) + "return pd.DataFrame(out, columns=['n', 'j', 'a', 'z', 'R']), val[a:e+1], worst[a:e+1], size[a:e+1]\n")
a0 = days.searchsorted(pd.Timestamp('2005-02-01')); z0 = days.searchsorted(pd.Timestamp('2026-03-11')); NB = (z0 - a0)//126; B = np.array([a0 + 126*i for i in range(NB)]); rng = np.random.default_rng(7); P0 = rng.integers(0, NB, (6000, 4)); OUT = [(lambda pool: pool[rng.integers(0, NB, (400, 4))])(rng.integers(0, NB, NB)) for _ in range(200)]
def odds_(T, P=P0): M = marks(T); f, l = np.searchsorted(M[0], B), np.searchsorted(M[0], B + 126); return (lambda x: prob(*M, f, l, x, B, .75))
ret = F['close'].pct_change(fill_method=None).to_numpy(float); full = lambda: account(5, '2005-02-01', '2026-03-11')
def alike(t, j, held, new):
    x = ret[t-60:t, j]; c = 0
    for (_, i) in held: y = ret[t-60:t, i]; ok = np.isfinite(x) & np.isfinite(y); c += ok.sum() > 40 and np.corrcoef(x[ok], y[ok])[0, 1] > .6
    return c >= 2
if part == 'M':
    D = {}
    for n, h in (('plain', lambda *q: False), ('ALIKE', alike), ('NEW2', lambda t, j, held, new: sum(new.values()) >= 2)):
        HOOK = h; T, *_ = full(); g = odds_(T); p = g(P0); D[n] = np.array([g(x) for x in OUT]); print(f'{n:6s} {len(T)} trades {T.R.mean():+.3f}R | passed {p[0]:.0f}%, failed {p[1]:.0f}% | fails less than plain in {100*(D[n][:,1] < D["plain"][:,1]).mean():.0f}%, passes more in {100*(D[n][:,0] > D["plain"][:,0]).mean():.0f}% of redraws', flush=True)
else:
    HOOK = lambda *q: False
    for s in (.0002, .0007, .0012, .002): SIDE = s; T, v, w, size = full(); p = odds_(T)(P0); print(f'cost per side {100*s:.2f}%: {T.R.mean():+.3f}R, passed {p[0]:.0f}%, failed {p[1]:.0f}%', flush=True)
    SIDE = .0007; T, v, w, size = full(); d = .75*(w[1:] - v[:-1]); i = np.argsort(d)[:8]; dd = days[a0+1:a0+1+len(d)]; print('worst days at the low:', [(str(dd[k].date()), round(float(d[k]), 1), int(size[k])) for k in i]); print({f'under -{x}%': int((d <= -x).sum()) for x in (1, 2, 3, 5)}, 'of', len(d), 'days | open trades: average', round(size.mean(), 1), '| all 5 open', round(100*(size == 5).mean()), '% of days')
    r = (T.sort_values('z').R < 0).to_numpy(); m = c = 0
    for x in r: c = c + 1 if x else 0; m = max(m, c)
    e = .75*v; pk = np.maximum.accumulate(e); u = c2 = 0
    for x in e < pk: c2 = c2 + 1 if x else 0; u = max(u, c2)
    print('longest losing run', m, 'trades | longest wait for a new high', round(u/21), 'months | deepest fall', round(float((e - pk).min()), 1), '%')
