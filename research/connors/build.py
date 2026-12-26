"""Build-period search (2011-2018 only). Usage: python research/connors/build.py STAGE. Appends every configuration to configs.csv."""
import functools, sys, time
from concurrent.futures import ProcessPoolExecutor
from lib import *
from falcon.strategies import rsi

def scores(F, name, a):
    """-> list of (side, score frame). Frames are masked by `known` in go()."""
    c, o, h, l, v, r, atr = (F[k] for k in ('c', 'o', 'h', 'l', 'v', 'ret', 'atr')); ma = lambda n: c.rolling(n).mean(); vol = r.rolling(60).std(); wk = pd.Series(F['week_end'], c.index)
    week = lambda x: x.where(wk, axis=0); pc = F['pc']; r5 = c/c.shift(a.get('look', 5)) - 1; m5 = F['m']/F['m'].shift(a.get('look', 5)) - 1
    mom = c.shift(21)/c.shift(252) - 1; rs = .4*c.pct_change(63, fill_method=None) + .2*sum(c.pct_change(n, fill_method=None) for n in (126, 189, 252))
    rel = r5.sub(m5, axis=0)/vol; vx = v/v.shift().rolling(50).mean(); gap = o/pc - 1; day = c/pc - 1
    top = lambda x, q: x.where(F['known']).rank(axis=1, pct=True) >= q       # rank over the whole list; only used for the two-step rules
    if name == 'rev': return [(1, week(-r5))]
    if name == 'rev_up': return [(1, week(-r5.where(c > ma(200))))]
    if name == 'rev_rel': return [(1, week(-rel))]
    if name == 'rev_rel_up': return [(1, week(-rel.where(c > ma(200))))]
    if name == 'rev_rel_ls': return [(1, week(-rel)), (-1, week(rel))]
    if name == 'mom': return [(1, week(mom))]
    if name == 'rs': return [(1, week(rs))]
    if name == 'mom_vol': return [(1, week(mom/vol))]
    if name == 'mom_ls': return [(1, week(mom/vol)), (-1, week(-mom/vol))]
    if name == 'high52': return [(1, week(c/h.rolling(252).max()))]
    if name == 'mom_pull': return [(1, week(-rel.where((mom/vol) .where(F['known']).gt((mom/vol).where(F['known']).median(axis=1), axis=0))))]
    if name == 'fall_nogap': return [(1, (-(c - o)/atr).where((c - o < -a['x']*atr) & (gap.abs() < .01)))]
    if name == 'fall_up': return [(1, (-(c - o)/atr).where((c - o < -a['x']*atr) & (gap.abs() < .01) & (c > ma(200))))]
    if name == 'gap_up': return [(1, ((o - pc)/atr).where((o - pc > a['x']*atr) & (vx > 1.5) & (c > o)))]
    if name == 'gap_dn': return [(-1, ((pc - o)/atr).where((pc - o > a['x']*atr) & (vx > 1.5) & (c < o)))]
    if name == 'gap_ls': return [(1, ((o - pc)/atr).where((o - pc > a['x']*atr) & (vx > 1.5) & (c > o))), (-1, ((pc - o)/atr).where((pc - o > a['x']*atr) & (vx > 1.5) & (c < o)))]
    if name == 'react': z = day.sub(F['mkt'], axis=0)/r.shift().rolling(60).std(); return [(1, z.where((z > a['x']) & (vx > 2)))]        # any big up day on volume, gap or not
    if name == 'react_dn': z = day.sub(F['mkt'], axis=0)/r.shift().rolling(60).std(); return [(1, (-z).where((z < -a['x']) & (vx > 2)))]   # buy a big down day on volume
    if name == 'volshock': return [(1, week(v.rolling(5).mean()/v.shift(5).rolling(50).mean()))]
    if name == 'squeeze': n = atr/c; s = (h.rolling(10).max() - l.rolling(10).min())/atr; return [(1, (-s.shift()).where((c > h.shift().rolling(10).max()) & (c > ma(200)) & (s.shift() < a['x'])))]
    if name == 'lowvol_mom': return [(1, week((mom/vol/vol)))]
    if name == 'panic': return [(1, (-rel).where((m5 < -a['x']).to_numpy()[:, None] & F['known'].to_numpy()))]                       # whole market fell: buy the hardest hit
    if name == 'mdip':                                                                                                             # the whole market is oversold; `pick` chooses the stocks
        M = F['m'] if a.get('mkt') != 'US500' else data.stooq('2009-01-01')['US500'].close.reindex(c.index).ffill(); on = {'rsi': rsi(M, 2) < a['x'], 'fall': M/M.shift(5) - 1 < -a['x'], 'low': M <= M.rolling(int(a['x'])).min()}[a['when']]
        if a.get('trend'): on &= M > M.rolling(200).mean()
        s = {'rs': rs, 'hit': -rel, 'beta': r.rolling(120).cov(F['mkt']), 'calm': -vol, 'mom': mom}[a['pick']]
        return [(1, s.where(on.to_numpy()[:, None] & F['known'].to_numpy()))]
    raise KeyError(name)

def leave_for(F, kind):
    c = F['c']
    if kind is None: return None
    m = c.rolling(int(kind[2:])).mean(); return {1: (c > m).to_numpy(), -1: (c < m).to_numpy()}

@functools.lru_cache(1)
def load(): P = panel(); return P, feats(P)          # once per worker

def go(a):
    t0 = time.time(); P, F = load(); kn = F['known']; reg = F['up'].to_numpy()[:, None]
    legs = [(s, x.where(kn & (reg if a.get('regime') else True)).to_numpy()) for s, x in scores(F, a['rule'], a)]
    kw = dict(span=BUILD, atr=F['atr'].to_numpy(), k=a['k'], hold=a['hold'], per_day=a['n'], per_week=a.get('pw', 99), week=F['week'], leave=leave_for(F, a.get('exit')), target=a.get('target'))
    S = Sim(P); fc = np.arange(P['nf']); pool = kn.to_numpy(); t = S.run(legs, fc, **kw); out = dict(a, **{'F_'+k: v for k, v in summary(t, BUILD).items()})
    rk = {k: kw[k] for k in ('span', 'atr', 'k', 'hold', 'leave', 'target')}
    if len(t) >= 30:
        out['F_rand_sameday'] = round(np.mean([S.run(legs, fc, rng=np.random.default_rng(i), pool=pool, **kw).R.mean() for i in range(8)]), 3)
        out['F_rand_anyday'] = round(np.mean([S.rand_days(t, fc, pool=pool, rng=np.random.default_rng(i), **rk) for i in range(8)]), 3)
    G = [S.run(legs, g, **kw) for g in P['groups']]; w = pd.concat(G); out.update({'W_'+k: v for k, v in summary(w, BUILD).items() if k != 'min_year'})
    if len(w) >= 30: out['W_per_week'] = round(out['W_per_week']/10, 2); out['W_rand_sameday'] = round(np.mean([S.run(legs, g, rng=np.random.default_rng(9), pool=pool, **kw).R.mean() for g in P['groups']]), 3); out['W_groups_pos'] = sum(g.R.mean() > 0 for g in G)
    for s in (1, -1):
        if len(legs) > 1: out[f'W_side{s}'] = round(w[w.side == s].R.mean(), 3)
    print(a["rule"], round(time.time() - t0), "s", flush=True); return out

B = dict(k=2.5, n=3)
STAGES = {'1': [dict(rule='rev', hold=5, **B), dict(rule='rev_up', hold=5, **B), dict(rule='rev_rel', hold=5, **B), dict(rule='rev_rel_up', hold=5, **B),
    dict(rule='rev_rel_ls', hold=5, k=2.5, n=2), dict(rule='mom', hold=20, **B), dict(rule='rs', hold=20, **B), dict(rule='mom_vol', hold=20, **B), dict(rule='mom_ls', hold=20, k=2.5, n=2),
    dict(rule='high52', hold=20, **B), dict(rule='mom_pull', hold=10, **B), dict(rule='fall_nogap', x=1., hold=5, k=2.5, n=1, pw=4), dict(rule='fall_up', x=1., hold=5, k=2.5, n=1, pw=4),
    dict(rule='gap_up', x=1., hold=20, k=2.5, n=2, pw=4), dict(rule='gap_dn', x=1., hold=20, k=2.5, n=2, pw=4), dict(rule='react', x=2., hold=20, k=2.5, n=2, pw=4), dict(rule='react_dn', x=2., hold=10, k=2.5, n=2, pw=4),
    dict(rule='volshock', hold=20, **B), dict(rule='squeeze', x=3., hold=20, k=2.5, n=1, pw=4), dict(rule='panic', x=.02, hold=5, k=2.5, n=3, pw=6)]}

D = dict(rule='mdip', k=2.5, n=2, pw=4, hold=5)
STAGES['2'] = [dict(D, when='rsi', x=10, pick=p) for p in ('rs', 'hit', 'beta', 'calm')] + [dict(D, when='rsi', x=10, pick=p, trend=1) for p in ('rs', 'hit', 'beta')] + [
    dict(D, when='low', x=7, pick='hit'), dict(D, when='fall', x=.01, pick='hit'), dict(D, when='rsi', x=10, pick='hit', hold=10), dict(D, when='rsi', x=10, pick='hit', exit='ma5', hold=10),
    dict(rule='mom', hold=60, k=4, n=3), dict(rule='rs', hold=60, k=4, n=3), dict(rule='rs', hold=20, k=2.5, n=3, regime=1), dict(rule='react', x=3., hold=40, k=4, n=2, pw=4)]

E = dict(rule='mdip', when='rsi', pick='rs', k=2.5, n=4, pw=4, hold=5)
STAGES['3'] = [dict(E, x=x, trend=1) for x in (10, 20, 30, 40)] + [dict(E, x=x) for x in (20, 30)] + [dict(E, x=30, trend=1, hold=10), dict(E, x=30, trend=1, exit='ma5', hold=10), dict(E, x=30, trend=1, pick='mom'), dict(E, x=30, trend=1, k=1.5), dict(E, x=20, trend=1, n=6, pw=6)]

G = dict(rule='mdip', when='rsi', x=20, pick='rs', trend=1, k=2.5, n=6, pw=6, hold=5)       # centre (already run in stage 3) and its neighbours
STAGES['4'] = [dict(G, **z) for z in (dict(x=15), dict(x=25), dict(hold=3), dict(hold=7), dict(k=2.), dict(k=3.), dict(n=5, pw=5), dict(pick='mom'), dict(trend=None), dict(mkt='US500'))]

N = dict(G, trend=None)        # simpler centre without the 200-day filter (already run in stage 4): its own neighbours
STAGES['5'] = [dict(N, x=15), dict(N, x=25), dict(N, hold=7), dict(N, n=3)]

if __name__ == '__main__':
    panel(); J = STAGES[sys.argv[1]]
    with ProcessPoolExecutor(3) as ex: R = pd.DataFrame(list(ex.map(go, J)))
    R.insert(0, 'stage', sys.argv[1]); f = HERE/'configs.csv'; old = pd.read_csv(f) if f.exists() else pd.DataFrame()
    A = pd.concat([old, R], ignore_index=True); A.to_csv(f, index=False); pd.set_option('display.width', 330); pd.set_option('display.max_columns', 60)
    ps = [c for c in ('rule', 'x', 'look', 'hold', 'k', 'n', 'pw', 'exit', 'target', 'regime', 'when', 'pick', 'trend', 'mkt') if c in R]
    print(R[ps + [c for c in R if c[:2] == 'F_']].to_string()); print(R[ps + [c for c in R if c[:2] == 'W_']].to_string()); print('configurations so far:', len(A))
