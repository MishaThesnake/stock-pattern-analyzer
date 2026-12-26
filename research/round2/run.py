"""Round 2: choose on the build years, judge once on the check years. -> reports/round2_*.csv"""
import os
from concurrent.futures import ProcessPoolExecutor
from lib import *
SPAN = dict(stock=(('2005-02-01', '2015-12-31'), ('2016-01-01', '2026-03-11')), metal=(('2005-02-01', '2015-12-31'), ('2016-01-01', '2026-12-18')), crypto=(('2018-01-01', '2022-06-30'), ('2022-07-01', '2026-12-18'))); SPAN['mid'] = SPAN['stock']
EXIT = dict(ma50=dict(ma='ma50'), ma20=dict(ma='ma20'), chand=dict(trail=4.))
GRID = dict(
    F1=list(product((10, 20), (3, 6), (5, 10), (0, 1))), F2=list(product((.7, .85), (2, 3), ('ma50', 'chand'), (0, 1))), F3=list(product((20, 55), (2, 3), ('ma50', 'chand'), (0, 1))), F4=list(product((.03, .05), (20, 60), (2, 3), (0, 1))),
    F5=list(product((0, 1), (0, .5), (2.5, 3.5), ('ma20', 'chand'))), F6=list(product((20, 55), (2, 3), ('ma50', 'chand'))), F7=list(product((.5, .7), (2, 3), ('ma50', 'chand'), (0, 1))), F8=list(product((3, 6), (20, 60), (0, 1), (0, 1))))
KIND = dict(F5='crypto', F6='metal')

def rule(F, fam, g):
    """-> (score frame with nan where there is no signal, simulator settings)"""
    c, o, h, l, rs, el, mk = F['close'], F['open'], F['high'], F['low'], F['rs'], F['elig'], F['mok']; score = F['raw']; out = lambda sig, kw: (score.where(sig & el & score.notna()), kw); M = lambda sig, on: sig.mul(mk, axis=0).astype(bool) if on else sig
    if fam == 'F1':
        low = F['mrsi'] < g[0]; wk = pd.Series((c.index + pd.Timedelta(days=1)).to_period('W-SUN'), c.index); low &= ~wk.where(low).duplicated(); sig = el.mul(low, axis=0).astype(bool); return out(M(sig, g[3]), dict(k=2.5, hold=g[2], per=g[1], slots=2*g[1]))
    if fam == 'F2': return out(M((rs >= g[0]) & (c > F['ma50']) & (F['ma50'] > F['ma200']) & (l <= F['ema21']) & (c > F['ema21']) & (c > o), g[3]), dict(k=g[1], **EXIT[g[2]]))
    if fam == 'F3': return out(M((rs >= .7) & (c > c.shift().rolling(g[0]).max()), g[3]), dict(k=g[1], **EXIT[g[2]]))
    if fam == 'F4': return out(M((o >= (1 + g[0])*c.shift()) & (c >= o) & (F['vx'] >= 2), g[3]), dict(k=g[2], hold=g[1]))
    if fam == 'F5': u = F['ma20'] + 2*c.rolling(20).std(); return out(M((c > u) & (c.shift() <= u.shift()) & (rs >= g[1]), g[0]), dict(k=g[2], **EXIT[g[3]]))
    if fam == 'F6': return out((c > F['ma200']) & (F['ma50'] > F['ma200']) & (c > c.shift().rolling(g[0]).max()), dict(k=g[1], **EXIT[g[2]]))
    if fam == 'F7':
        burst = ((c - c.shift()) > 2*F['atr'].shift()) & (F['vx'] >= 2); quiet = (F['vx'] < .8) & (c < c.shift()) & (burst.shift().rolling(10).max() > 0); return out(M((quiet.shift().rolling(3).max() > 0) & (c > h.shift()) & (rs >= g[0]), g[3]), dict(k=g[1], **EXIT[g[2]]))
    if fam == 'F8': score = F['smooth']; w = pd.Series(c.index.to_period('W'), c.index); sig = el.mul(~w.duplicated(), axis=0).astype(bool) & (score > 0); sig = M(sig, g[3]); top = score.where(sig).rank(axis=1, ascending=False) <= g[0]; return score.where(top), dict(k=3., hold=g[1], per=g[0], slots=2*g[0], trail=3.*g[2])

def test(fam):
    kind = KIND.get(fam, 'stock'); b = Bench(kind); (a0, z0), (a1, z1) = SPAN[kind]; rows = []
    for g in GRID[fam]:
        sc, kw = rule(b.F, fam, g); t = b.run(sc, a0, z0, **kw); rows.append(dict(fam=fam, cfg=str(g), **line(t), t=t.R.mean()/t.R.std()*np.sqrt(len(t)) if len(t) > 30 else -9.))
    G = pd.DataFrame(rows); i = int(G.t.idxmax()); best = GRID[fam][i]; res = dict(fam=fam, cfg=str(best), build_n=G.n[i], build_R=G.R[i], build_R2x=G.R2x[i], build_up=100*(G.R > 0).mean(), opened=bool(G.R2x[i] > 0))
    if not res['opened']: return res, G, None
    sc, kw = rule(b.F, fam, best); t = b.run(sc, a1, z1, **kw); x = line(t); up = []
    for k, g in enumerate(GRID[fam]): s, q = rule(b.F, fam, g); r = b.run(s, a1, z1, **q).R.mean(); up.append(r > 0); G.loc[k, 'check_R'] = r
    rng = np.random.default_rng(7); same, shuf = ([b.random(sc, a1, z1, rng, m, **kw).R.mean() for _ in range(200)] for m in (True, False)); yrs = (T(z1) - T(a1)).days/365.25
    res |= {'chk_'+k: v for k, v in x.items()} | dict(per_week=x['n']/yrs/52.18, days=(t.exit_date - t.entry_date).dt.days.mean(), rand_same=np.mean(same), p_same=np.mean(np.array(same) >= x['R']), rand_shuf=np.mean(shuf), p_shuf=np.mean(np.array(shuf) >= x['R']), check_up=100*np.mean(up), years_up=f"{int((t.groupby(t.entry_date.dt.year).R.sum() > 0).sum())}/{t.entry_date.dt.year.nunique()}")
    res['marks'] = ''.join('Y' if m else 'n' for m in (x['lo'] > 0, x['R2x'] > 0, res['p_same'] < .1 and res['p_shuf'] < .1, x['less3'] > 0, res['check_up'] >= 60))
    if kind == 'stock': m = Bench('mid'); s, q = rule(m.F, fam, best); y = line(m.run(s, a1, z1, **q)); res |= dict(mid_n=y['n'], mid_R=y['R'], mid_lo=y['lo'])
    return res, G, t.assign(fam=fam)

if __name__ == '__main__':
    for k in ('stock', 'mid', 'crypto', 'metal'): print(k, {n: v.shape for n, v in panel(k).items() if n in ('close', 'elig')}, flush=True)          # built once, before the workers start
    with ProcessPoolExecutor(min(4, max(1, (os.cpu_count() or 2)//2))) as ex: out = list(ex.map(test, GRID))
    pd.set_option('display.width', 260, 'display.max_columns', 40); S = pd.DataFrame([r for r, _, _ in out]).round(3); S.to_csv('reports/round2_summary.csv', index=False); pd.concat([g for _, g, _ in out]).round(3).to_csv('reports/round2_grid.csv', index=False); pd.concat([t for *_, t in out if t is not None]).to_pickle(CACHE/'trades.pkl')
    print(S.set_index('fam').T.to_string())
