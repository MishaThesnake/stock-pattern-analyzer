"""Round 3: choose on the build years, judge once on the check years. -> reports/round3_*.csv"""
import os
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from lib3 import *
EARN = 'data/raw/earnings/earnings.parquet'; OLD = (('2005-02-01', '2015-12-31'), ('2016-01-01', '2026-03-11')); NEW = (('2010-07-01', '2016-12-31'), ('2017-01-01', '2026-03-11')); IDX = (OLD[0], ('2016-01-01', '2026-12-18'))
SPAN = dict(G1=NEW, G2=NEW, G3=NEW, G4=IDX, G5=OLD, G6=OLD, G7=OLD, G8=NEW, G9=NEW); CACHE = lib.CACHE
GRID = dict(G1=list(product((.04, .08), (.10, .25), (20, 60), (2, 3))), G2=list(product((.10, .25), (-99, 1), (20, 60), (0, 1))), G3=list(product((.15, .25), (2, 3), ('hold', 'ma50'), (0, 1))), G4=list(product((.05, .08), (2, 3), (10, 20))),
    G5=list(product((0, 1), (0, 1), (1.5, 2.5), (10, 20))), G6=list(product((.3, .5), (1.5, 2.5), (5, 10))), G7=list(product((.02, .04), (2, 3), (20, 60))), G8=list(product((2.5, 3.5), (5, 10), (2.5, 3.5), (0, 1))), G9=list(product((5, 10), (0, .5), (0, 1))))
NAME = dict(G1='earnings gap', G2='growth surprise drift', G3='growth leader pullback', G4='index pullback', G5='failed leader short', G6='weak-market short', G7='hidden strength', G8='panic without news', G9='before earnings')

def index_panel():
    from falcon import data; w = data.stooq(); w = {s: w[s] for s in data.INDICES}; W = {k: pd.DataFrame({s: x[k] for s, x in w.items()}).sort_index() for k in ('open', 'high', 'low', 'close', 'volume')}; W = {k: v[W['close'].notna().sum(axis=1) >= 4] for k, v in W.items()}; return W | dict(elig=W['close'].notna(), mkt=W['close']['US100'].ffill())

def earnings(F, d=None):
    """date x name frames: rep (first session after a report), rev, eps, sue on that day; krev, keps from the next session after the filing; soon (sessions until the expected report)."""
    d = pd.read_parquet(EARN) if d is None else d; i, names = F['close'].index, F['close'].columns; d = d[d.ticker.isin(names)].copy(); d['t'] = i.searchsorted(pd.to_datetime(d.first_tradeable_session).to_numpy().astype(i.values.dtype)); d = d.sort_values('announced_at').drop_duplicates(['ticker', 't']); col = names.get_indexer(d.ticker); n = len(i)
    X = {k: np.full((n, len(names)), np.nan) for k in ('rep', 'rev', 'eps', 'sue', 'krev', 'keps', 'soon')}; ok = (d.t < n).to_numpy()
    for k, v in (('rep', np.ones(len(d))), ('rev', d.revenue_yoy_change), ('eps', d.eps_yoy_change), ('sue', d.sue)): X[k][d.t.to_numpy()[ok], col[ok]] = np.asarray(v, float)[ok]
    f = pd.to_datetime(d.statement_accepted_at).dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize(); t = np.maximum(i.searchsorted(f.to_numpy().astype(i.values.dtype), side='right'), d.t + 0); g = (t < n).to_numpy()
    for k, v in (('krev', d.revenue_yoy_change), ('keps', d.eps_yoy_change)): X[k][t.to_numpy()[g], col[g]] = np.asarray(v, float)[g]
    e = pd.to_datetime(d.first_tradeable_session) + pd.Timedelta(days=364)          # known a year ahead
    for q, j in zip(e, col):
        m = int(np.busday_count(i[0].date(), q.date())); last = i.searchsorted(q)
        for back in range(1, 12):
            if last < n and 0 <= last - back: X['soon'][last - back, j] = back
            elif last >= n: s = n - 1; gap = int(np.busday_count(i[s].date(), q.date())); s2 = n - 1 - (back - gap); (gap <= back and 0 <= s2 < n) and X['soon'].__setitem__((s2, j), back)
    out = {k: pd.DataFrame(v, i, names) for k, v in X.items()}; out['rep'] = out['rep'].notna(); out['krev'], out['keps'] = out['krev'].ffill(limit=100), out['keps'].ffill(limit=100); return out

def more(F):
    c = F['close']; m = F['mkt']; F['ema20'] = c.ewm(span=20, adjust=False, min_periods=20).mean(); F['ema50'] = c.ewm(span=50, adjust=False, min_periods=50).mean(); F['m50'] = m > m.rolling(50).mean(); return F

def rule(F, fam, g, control=False):
    """-> (score with nan where there is no signal, simulator settings). control=True drops the growth numbers (G1, G2) or asks for news (G8)."""
    c, o, h, l, A, rs, el, mk = F['close'], F['open'], F['high'], F['low'], F['atr'], F['rs'], F['elig'], F['mok']; pc = c.shift(); raw = F['raw']; on = lambda s, x: s.mul(x, axis=0).astype(bool); out = lambda sig, sc, **kw: (sc.where(sig & el & sc.notna()), kw)
    if fam == 'G1': grow = True if control else F['rev'] >= g[1]; return out(F['rep'] & (o >= (1 + g[0])*pc) & (c >= o) & grow & (pc/pc.shift(30) < 1.3), raw, k=g[3], hold=g[2])
    if fam == 'G2': grow = True if control else (F['rev'] >= g[0]) & (F['eps'] >= .25) & ((F['sue'] >= g[1]) | (g[1] < -9)); return out(F['rep'] & (c >= 1.02*pc) & grow, raw, k=3., hold=g[2], **(dict(ma='ma50') if g[3] else {}))
    if fam == 'G3': near = ((l - F['ma50']) <= .5*A).astype(float).rolling(5).max() > 0; s = (F['krev'] >= g[0]) & (F['keps'] >= .2) & (c > F['ma200']) & near & (c > h.shift()) & (c > F['ma50']); return out(on(s, mk) if g[3] else s, raw, k=g[1], **(dict(hold=20) if g[2] == 'hold' else dict(ma='ma50')))
    if fam == 'G4': low = c/c.rolling(50).max() - 1; s = (c > F['ma200']) & (low.rolling(5).min() <= -g[0]) & (c > h.shift()); s &= ~(s.shift().rolling(5).max() > 0); return out(s, -low, k=g[1], hold=g[2])
    if fam == 'G5': top = ((c/c.rolling(120).max()) >= .95).astype(float).rolling(40).max() > 0; s = top & (F['ma20'] < F['ma20'].shift(5)) & (h >= F['ema20']) & (c < F['ema20']) & (c < o); s = s & (F['vx'] < 1) if g[0] else s; return out(on(s, ~F['m50'].astype(bool)) if g[1] else s, 1 - rs, k=g[2], hold=g[3], d=-1)
    if fam == 'G6': a, b = F['ema21'], F['ema50']; near = (h >= .99*a).astype(float).rolling(3).max() > 0; s = (c < a) & (a < b) & (a < a.shift(5)) & (b < b.shift(5)) & near & (c < l.shift()) & (rs <= g[0]); return out(on(s, ~mk.astype(bool)), 1 - rs, k=g[1], hold=g[2], d=-1)
    if fam == 'G7': m = F['mkt']; s = (c > c.shift(10)) & (c >= .9*c.rolling(250, min_periods=200).max()) & (c > c.shift().rolling(5).max()); return out(on(s, m/m.shift(10) - 1 <= -g[0]), raw, k=g[1], hold=g[2])
    if fam == 'G8': fall = (c - c.shift(5))/A; news = F['rep'].astype(float).rolling(5, min_periods=1).max() > 0; s = (c > F['ma200']) & (fall <= -g[0]) & (news if control else ~news); return out(on(s, mk) if g[3] else s, -fall, k=g[2], hold=g[1])
    if fam == 'G9': s = (F['soon'] == g[0]) & (rs >= g[1]); return out(on(s, mk) if g[2] else s, raw, k=3., hold=g[0] - 2)          # bought at the next open, sold at the open one session before the expected day

def bench(fam, kind='stock'):
    if fam == 'G4': b = Bench3('index', index_panel(), (.02, .026))
    else: b = Bench3(kind)
    b.F = more(b.F)
    if SPAN[fam] is NEW: b.F |= earnings(b.F)
    return b

def test(fam):
    b = bench(fam); (a0, z0), (a1, z1) = SPAN[fam]; rows = []
    for g in GRID[fam]: sc, kw = rule(b.F, fam, g); t = b.run(sc, a0, z0, **kw); rows.append(dict(fam=fam, cfg=str(g), **line(t), t=t.R.mean()/t.R.std()*np.sqrt(len(t)) if len(t) >= 40 else -9.))
    G = pd.DataFrame(rows); i = int(G.t.idxmax()); best = GRID[fam][i]; res = dict(fam=fam, name=NAME[fam], cfg=str(best), build_n=G.n[i], build_R=G.R[i], build_R2x=G.R2x[i], build_up=100*(G.R > 0).mean(), opened=bool(G.R2x[i] > 0 and G.t[i] > -9))
    if not res['opened']: return res, G, None
    sc, kw = rule(b.F, fam, best); t = b.run(sc, a1, z1, **kw); x = line(t); up = []
    for k, g in enumerate(GRID[fam]): s, q = rule(b.F, fam, g); r = b.run(s, a1, z1, **q).R.mean(); up.append(r > 0); G.loc[k, 'check_R'] = r
    rng = np.random.default_rng(7); same, shuf = ([b.random(sc, a1, z1, rng, m, **kw).R.mean() for _ in range(200)] for m in (True, False)); yrs = (T(z1) - T(a1)).days/365.25
    res |= {'chk_'+k: v for k, v in x.items()} | dict(per_week=x['n']/yrs/52.18, days=(t.exit_date - t.entry_date).dt.days.mean(), rand_same=np.mean(same), p_same=np.mean(np.array(same) >= x['R']), rand_shuf=np.mean(shuf), p_shuf=np.mean(np.array(shuf) >= x['R']), check_up=100*np.mean(up), years_up=f"{int((t.groupby(t.entry_date.dt.year).R.sum() > 0).sum())}/{t.entry_date.dt.year.nunique()}")
    res['marks'] = ''.join('Y' if m else 'n' for m in (x['lo'] > 0, x['R2x'] > 0, res['p_same'] < .1 and res['p_shuf'] < .1, x['less3'] > 0, res['check_up'] >= 60))
    if fam in ('G1', 'G2', 'G8'): s, q = rule(b.F, fam, best, True); y = line(b.run(s, a1, z1, **q)); res |= dict(control_n=y['n'], control_R=y['R'])
    if fam != 'G4': m = bench(fam, 'mid'); s, q = rule(m.F, fam, best); y = line(m.run(s, a1, z1, **q)); res |= dict(mid_n=y['n'], mid_R=y['R'], mid_lo=y['lo'])
    return res, G, t.assign(fam=fam)

if __name__ == '__main__':
    with ProcessPoolExecutor(min(4, max(1, (os.cpu_count() or 2)//2))) as ex: out = list(ex.map(test, GRID))
    pd.set_option('display.width', 280, 'display.max_columns', 40); S = pd.DataFrame([r for r, _, _ in out]).round(3); S.to_csv('reports/round3_summary.csv', index=False); pd.concat([g for _, g, _ in out]).round(3).to_csv('reports/round3_grid.csv', index=False); N = pd.concat([t for *_, t in out if t is not None]); N.to_pickle(CACHE/'trades3.pkl'); print(S.set_index('fam').T.to_string())
    M = pd.concat([N, pd.read_pickle(CACHE/'trades.pkl').query("fam in ('F1','F3','F4','F8')")]); M = M[M.entry_date >= '2017']; m = M.groupby([M.exit_date.dt.to_period('M'), 'fam']).R.sum().unstack().fillna(0); print('\nmonthly correlation\n', m.corr().round(2).to_string())
