"""Why the two accounts differ: place handling. Option: a place and share sold at the open stay blocked until the next day (win70_acct.py), and signals the account skipped still block the share (win70.py table)."""
import sys; sys.path.insert(0, 'research/stress')
from team_simons import *
import paper_r2
s = open('research/stress/win70_acct.py', encoding='utf-8').read(); ns = {}; exec(s[:s.rindex("if __name__ == '__main__':")], ns); K, ft = ns['W'], ns['ft']; D = Data(pd.read_pickle('data/cache/r2/stock.pkl')); V = {'DIP': ('DIP', ns['DIPV']), 'PULL': ('STOCH', ns['PULV'])}
OUT = {}
for q, (n, v) in V.items():
    S, J = np.nonzero(np.isfinite(K.J[n][0]) & ft); R, Z, RR = K.run(n, v, S, J); OUT[q] = {(a, b): (r, z, rr, K.J[n][0][a, b]) for a, b, r, z, rr in zip(S, J, R, Z, RR)}
def replay(use, a, z, same_open, phantom, cap=5):
    """their trade results, my choice of trades"""
    lo, hi = K.days.searchsorted(pd.Timestamp(a)), K.days.searchsorted(pd.Timestamp(z)); X = {}
    for q in use:
        for (d, j), o in OUT[q].items():
            if lo <= d < hi and o[0] == o[0]: X.setdefault(d, []).append((-o[3], q, j, o))
    held, ghost, out = [], {}, []
    for d in sorted(X):
        t = d + 1; held = [h for h in held if h[0] > t or (h[0] == t and not (same_open and h[2]))]; new = dict.fromkeys(use, 0)
        for _, q, j, o in sorted(X[d], key=lambda y: y[:3]):
            if new[q] >= RULES[q]['per'] or (phantom and ghost.get((q, j), -1) >= t): continue
            busy = any(h[1] == j for h in held); full = len(held) >= cap
            if phantom: ghost[q, j] = o[1]; new[q] += 1
            if busy or full: continue
            if not phantom: new[q] += 1
            held.append((o[1], j, at_open(q, d, j, o))); out.append((o[0], d, j, o[1]))
    return pd.DataFrame(out, columns=['R', 's', 'j', 'z'])
def at_open(q, d, j, o): return (q, d, j) in OPEN
OPEN = set()
for q in V:
    old = RULES[q]['per']; RULES[q]['per'] = 9999; one = D.sig[q]
    for d, j in OUT[q]:                                                    # exits known at the open, from my own account run one signal at a time
        pass
    t = account(D, (q,), '2005-02-01', '2026-03-11', ft, places=9999); OPEN |= {(q, a, b) for a, b, w in zip(t.s, t.j, t.why) if w in ('gap', 'time/rule')}; RULES[q]['per'] = old
for n, u in SETS:
    for a, z in SPANS:
        o = ' | '.join(f'{lab} {len(t)} {100*(t.R > 0).mean():.1f}% {t.R.mean():+.3f}' for lab, t in (('theirs rebuilt', replay(u, a, z, False, True)), ('no phantom', replay(u, a, z, False, False)))); m = account(D, u, a, z, ft); print(f'{n:11s}{a[:4]} {o} | mine {len(m)} {100*(m.R > 0).mean():.1f}% {m.R.mean():+.3f}')
# how much does the order of choice matter: random priority among same-day signals
rng = np.random.default_rng(5); mom = D.mom
for n, u in SETS:
    for a, z in SPANS:
        w = []
        for k in range(60): D.mom = np.where(np.isfinite(mom), rng.random(mom.shape), np.nan); t = account(D, u, a, z, ft); w.append((100*(t.R > 0).mean(), t.R.mean(), len(t)))
        w = np.array(w); print(f'{n:11s}{a[:4]} random priority, 60 accounts: wins {w[:,0].mean():.1f}% (5-95%: {np.percentile(w[:,0],5):.1f}-{np.percentile(w[:,0],95):.1f}), R {w[:,1].mean():+.3f} ({np.percentile(w[:,1],5):+.3f} to {np.percentile(w[:,1],95):+.3f}), n {w[:,2].mean():.0f}')
