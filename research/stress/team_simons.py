"""Independent check of DIP70 and PULLBACK70 (Simons). Own indicators and own day-by-day account, written from the rules; nothing taken from win70.py's sim."""
import sys, warnings; warnings.filterwarnings('ignore'); sys.path[:0] = ['.', 'research/round2']
import numpy as np, pandas as pd
FEE, SWAP = .0007, .00022

def wilder2(x):
    """2-day RSI, plain loop"""
    out = np.full(len(x), np.nan); u = d = 0.
    for i in range(1, len(x)):
        g = x[i] - x[i-1]; u, d = (u + max(g, 0))/2, (d + max(-g, 0))/2; out[i] = 100*u/(u + d) if u + d > 0 else 50.
    return out

class Data:
    def __init__(s, W):
        c, h, l, o = (W[k] for k in ('close', 'high', 'low', 'open')); s.days = c.index; s.names = list(c.columns); s.O, s.H, s.L, s.C = (q.to_numpy(float) for q in (o, h, l, c)); el = W['elig']; y = c.shift(1)
        s.date = [d.toordinal() for d in s.days]
        s.atr = pd.concat([h - l, (h - y).abs(), (l - y).abs()]).groupby(level=0).max().reindex(s.days)[c.columns].rolling(20, min_periods=15).mean().to_numpy()
        mom = .4*(c/c.shift(63) - 1) + .2*(c/c.shift(126) - 1) + .2*(c/c.shift(189) - 1) + .2*(c/c.shift(252) - 1); rank = mom.where(el).rank(axis=1, pct=True); s.mom = mom.to_numpy(); s.weak = ~(rank >= .85).to_numpy()
        m = W['mkt']; bull = (m > m.rolling(200).mean()).to_numpy(); r2 = wilder2(m.to_numpy(float)); el = el.to_numpy(bool)
        first = np.zeros(len(m), bool); seen = set()
        for i, d in enumerate(s.days):                                     # first washed-out close of each calendar week
            k = d.isocalendar()[:2]
            if r2[i] < 10 and k not in seen: seen.add(k); first[i] = True
        s.sig = {'DIP': el & (first & bull)[:, None]}
        ll, hh = l.rolling(5).min(), h.rolling(5).max(); s.sig['PULL'] = el & (c > c.rolling(200, min_periods=180).mean()).to_numpy() & (rank >= .85).to_numpy() & (c - ll <= .3*(hh - ll)).to_numpy() & bull[:, None]

RULES = {'DIP': dict(per=6, hold=5, trail=3.), 'PULL': dict(per=3, hold=20, trail=0.)}

def account(D, use, a, z, allow, places=5, x=.3, f=2/3, fee=FEE, be_now=False, entry_day_target=True, slip=0., swap=SWAP, trail=None):
    lo, hi = D.days.searchsorted(pd.Timestamp(a)), D.days.searchsorted(pd.Timestamp(z)); book, done = {}, []
    def part(p, share, px, t): p['R'] += share*(px - p['e'] - fee*(px + p['e']) - swap*p['e']*(D.date[t] - D.date[p['t']]))/p['r']; p['left'] -= share
    def end(j, px, t, why):
        p = book.pop(j); first = p['left'] > .999; tail = (px - p['e'])/p['r']; part(p, p['left'], px, t); done.append(dict(rule=p['rule'], j=j, s=p['t'] - 1, z=t, R=p['R'], tail=np.nan if first else tail, why=why, cost=fee*2*p['e']/p['r'], nights=D.date[t] - D.date[p['t']], r=p['r']/p['e']))
    for t in range(lo + 1, len(D.days)):
        if t > hi and not book: break
        locked = set(); O, H, L, C = D.O[t], D.H[t], D.L[t], D.C[t]
        for j in [j for j in book if book[j]['out'] and C[j] == C[j]]: end(j, O[j], t, 'time/rule')          # planned sales at the open
        for j in [j for j in book if C[j] == C[j] and O[j] <= book[j]['stop']]: end(j, O[j], t, 'gap')        # gapped through the stop: known at the open
        if t - 1 < hi:                                                                                       # buys at the open
            cand = sorted(((D.mom[t-1, j], q, j) for q in use for j in np.flatnonzero(D.sig[q][t-1] & allow) if D.mom[t-1, j] == D.mom[t-1, j]), key=lambda v: -v[0]); new = dict.fromkeys(use, 0)
            for _, q, j in cand:
                if len(book) >= places: break
                a_ = D.atr[t-1, j]
                if j in book or new[q] >= RULES[q]['per'] or not (O[j] > 0 and C[j] == C[j] and a_ > 0) or 2.5*a_ >= .5*O[j]: continue
                r = max(2.5*a_, .005*O[j]); new[q] += 1; book[j] = dict(rule=q, t=t, e=O[j], r=r, stop=O[j] - r, atr=a_, left=1., R=0., top=O[j], bars=0, out=False, last=O[j], seen=t)
        for j in list(book):                                                                                 # the session
            p = book[j]
            if C[j] != C[j]:
                if D.date[t] - D.date[p['seen']] > 10: end(j, p['last'], t, 'gone')
                continue
            if L[j] <= p['stop']: end(j, p['stop'], t, 'stop'); continue
            goal = p['e'] + x*p['r']
            if p['left'] > .999 and (t > p['t'] or entry_day_target) and H[j] >= goal*(1 + slip):
                part(p, f, max(goal, O[j]), t); p['next'] = p['e']
                if be_now and C[j] < p['e']: end(j, p['e'], t, 'breakeven same day'); continue
            p['bars'] += 1; p['last'] = C[j]; p['seen'] = t; p['top'] = max(p['top'], C[j])
            if p['left'] > .999: p['out'] = p['bars'] >= RULES[p['rule']]['hold'] or (p['rule'] == 'PULL' and D.weak[t, j])
            else:
                g = RULES[p['rule']]['trail'] if trail is None else trail; p['stop'] = max(p['stop'], p['e'], p['top'] - g*p['atr'] if g else -1e9); p['out'] = p['bars'] >= 60
    for j in list(book): end(j, book[j]['last'], len(D.days) - 1, 'still open')
    return pd.DataFrame(done)
def line(t, a, z): wk = (pd.Timestamp(z) - pd.Timestamp(a)).days/7; return f'{len(t):4d} trades {len(t)/wk:.2f}/wk {100*(t.R > 0).mean():.1f}% wins {t.R.mean():+.3f}R (se {t.R.std()/len(t)**.5:.3f}) runner2R+ {100*(t["tail"] >= 2).mean():.1f}%'
SPANS = (('2005-02-01', '2016-01-01'), ('2016-01-01', '2026-03-11')); SETS = (('DIP70', ('DIP',)), ('PULLBACK70', ('PULL',)), ('both', ('DIP', 'PULL')))
if __name__ == '__main__':
    import paper_r2; W = pd.read_pickle('data/cache/r2/stock.pkl'); D = Data(W); ft = np.isin(D.names, list(paper_r2.listed())); every = np.ones(len(ft), bool)
    keep = {}
    for n, u in SETS:
        for a, z in SPANS: t = keep[n, a] = account(D, u, a, z, ft); print(f'{n:11s}{a[:4]}', line(t, a, z), dict(t.why.value_counts()))
    print('\ntrade by trade against win70.py'); s = open('research/stress/win70_acct.py', encoding='utf-8').read(); ns = {}; exec(s[:s.rindex("if __name__ == '__main__':")], ns); K = ns['W']
    print('signals equal:', {q: (int((np.isfinite(K.J[k][0]) & (D.days >= '2005-02-01')[:, None]).sum()), int((D.sig[q] & np.isfinite(D.mom) & (D.days >= '2005-02-01')[:, None]).sum()), int(((np.isfinite(K.J[k][0]) != (D.sig[q] & np.isfinite(D.mom))) & (D.days >= '2005-02-01')[:, None]).sum())) for q, k in (('DIP', 'DIP'), ('PULL', 'STOCH'))})
    for q, k, v in (('DIP', 'DIP', ns['DIPV']), ('PULL', 'STOCH', ns['PULV'])):
        for a, z in SPANS:
            m = account(D, (q,), a, z, ft, places=99); w = K.table(k, v, a, z, ft); g = m.merge(w, on=['s', 'j'], how='outer', suffixes=('', '_w'), indicator=True); b = g[g._merge == 'both']; e = (b.R - b.R_w).abs()
            print(f'{q:5s}{a[:4]} no place limit: mine {line(m, a, z)} | theirs n {len(w)} {100*(w.R > 0).mean():.1f}% {w.R.mean():+.3f}R | shared {len(b)}, R differs by >0.001 in {(e > .001).sum()}, max {e.max():.4f}; only mine {(g._merge == "left_only").sum()}, only theirs {(g._merge == "right_only").sum()}')
            if (e > .001).any(): print(b[e > .001][['s', 'j', 'z', 'z_w', 'R', 'R_w', 'why']].head(5))
