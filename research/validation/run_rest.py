"""Everything that is not in run_ab.py, brought to the same layout: C (manual), D (4H/1H), E and A4, A5 (champions), A6 parabolic short, A7 Bitcoin RSI, and the team's own versions. -> data/cache/val/*.pkl"""
import pickle, inspect
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from world import *
COL = ['cfg', 'sym', 'd', 'entry_date', 'exit_date', 'e', 'r', 'R', 'cost']
def save(key, name, cls, allt, base, base_cfg, twins=(), **k): pickle.dump(dict(strategy=key, name=name, cls=cls, all=allt, base=base, base_cfg=base_cfg, twins=np.asarray(twins, float), **k), open(OUT/f'RS_{key}.pkl', 'wb')); return f'{key} {name}: base {len(base)} trades {base.R.mean():+.3f}R, {allt.cfg.nunique()} settings, {np.mean(allt.groupby("cfg").R.mean() > 0):.0%} up'

# ---------- C: the manual ----------
C = dict(C1=('Trend pullback', '4H|any pullback|structure break|daily + weekly trend||2R'), C2=('Breakout and retest', '4H|retest + candle|30 bars|tight range|daily trend|2R'), C3=('Mean reversion', '4H|back inside|Bollinger 2 SD|any regime||mean'), C4=('Momentum pullback', '4H|directional candle|4 ATR impulse|any 15-62%||2R'), T6=('Momentum pullback', '4H|directional candle|4 ATR impulse|medium 38-62%||swing trail'))
def fx_trades():
    """fx.trades with the entry price and the risk added to each row; the rules are untouched."""
    from falcon import fx; s = inspect.getsource(fx.trades); assert s.count('out.append((j, z[0], R, C))') == 1; ns = dict(fx.__dict__); exec(s.replace('out.append((j, z[0], R, C))', 'out.append((j, z[0], R, C, e, r))'), ns); return ns['trades']
def manual(key):
    from falcon import fx; import manual4 as m; st, cfg = C[key]; tf, *k, how = cfg.split('|'); a = pd.read_parquet(m.OUT); a = a[a.strategy == st].copy(); a['cfg'] = a[['tf', 'entry', 'a', 'b', 'c', 'exit']].astype(str).agg('|'.join, axis=1); a['d'] = np.where(a.short, -1, 1); syms, sides = (['XAUUSD'], (False,)) if key == 'T6' else (m.SYMS, (False, True)); go = fx_trades(); out = []
    if key == 'T6': a = a[(a.sym == 'XAUUSD') & ~a.short & (a.tf == '4H')]
    for s in syms:
        h = fx.hourly(s)
        for sh in sides:
            f = fx.Frame(h, tf, sh); q = next(v for kk, v in fx.RULES[st](f).items() if (*kk, '', '', '')[:4] == tuple(k)); z = np.array(go(f, q, how, m.costs(s, sh, float(h.close.iloc[-1])))); ix = f.d.index
            if len(z): out.append(pd.DataFrame(dict(cfg=cfg, sym=s, d=-1 if sh else 1, entry_date=ix[z[:, 0].astype(int)], exit_date=ix[z[:, 1].astype(int).clip(max=len(ix)-1)], e=abs(z[:, 4]), r=z[:, 5], R=z[:, 2], cost=z[:, 3])))
    tw = np.array([[0., 0.]]*100)
    for s in syms:          # random twin: same market, side, count, stop size and exit, random bars
        h = fx.hourly(s)
        for sh in sides:
            f = fx.Frame(h, tf, sh); q = next(v for kk, v in fx.RULES[st](f).items() if (*kk, '', '', '')[:4] == tuple(k)); n = int(sum(((o.sym == s) & (o.d == (-1 if sh else 1))).sum() for o in out)); i = q['t'][q['t'] >= 260]; w = (f.c[i] - q['stop'][q['t'] >= 260])/f.A[i]; w = w[(w >= .5) & (w <= 8)]; pool = np.flatnonzero(np.isfinite(f.A) & (np.arange(len(f.c)) >= 260)); pool = pool[f.c[pool] < q['dyn'][pool]] if how == 'mean' else pool; co = m.costs(s, sh, float(h.close.iloc[-1]))
            for v in range(100): g = np.random.default_rng(v); t = np.sort(g.choice(pool, n, replace=False)); z = np.array(fx.trades(f, dict(t=t, kind='open', price=None, life=1, stop=f.c[t] - g.choice(w, n)*f.A[t], tgt=q['dyn'][t] if how == 'mean' else None, dyn=q['dyn']), how, co)); tw[v] += (z[:, 2].sum(), len(z))
    b = pd.concat(out, ignore_index=True); x = a[a.cfg == cfg]; assert len(x) == len(b) and abs(x.R.sum() - b.R.sum()) < 1e-6, (len(x), len(b))
    return save(key, 'gold momentum pullback (team)' if key == 'T6' else st, 'fx', a[['cfg', 'sym', 'd', 'entry_date', 'exit_date', 'R', 'cost']], b, cfg, tw[:, 0]/tw[:, 1])
def s0(_):
    import s0 as z; a = pd.read_parquet('data/cache/lab_s0.parquet'); a['d'] = np.where(a.short, -1, 1); a['e'] = a.entry.abs(); a['r'] = (a.entry - a.stop).abs(); return save('D1', '4H trend + 1H pullback', 'fx', a[COL], a[a.cfg == z.BASE][COL].reset_index(drop=True), z.BASE)

# ---------- champions ----------
CH = dict(A4=('KULL', 'Qullamaggie breakout'), A5=('PIVOT', 'Episodic pivot'), E1=('LUK', 'Martin Luk pullback'), E2=('LAW', 'J Law first dip'), E3=('VCP', 'VCP breakout'), E4=('KELL', 'Oliver Kell wedge pop'), E5=('SHORT', 'Shorting the bounce'))
def champ(key):
    import rules; k, nm = CH[key]; a = pd.read_parquet('data/cache/champ_portfolio.parquet'); a = a[(a.rule == k) & (a.entry_date >= '2005-01-01')].copy(); a['d'] = -1 if k == 'SHORT' else 1; a['e'], a['r'] = a.entry, (a.entry - a.stop).abs(); b = rules.NAMES[k][0]; return save(key, nm, 'wide', a[COL], a[a.cfg == b][COL].reset_index(drop=True), b)
def parabolic(_):
    d = pd.read_parquet('data/cache/us_all.parquet'); G = list(product((.5, .35, .75), (3, 2, 5), (10, 5, 20))); out = []; pools = []
    for s, x in d.groupby('ticker', sort=False):
        x = x.set_index('date'); x = x[~x.index.duplicated()]
        if len(x) < 60: continue
        dv = (x.close*x.volume).rolling(20).mean(); c = x.close; up10 = c/c.shift(10) - 1
        if not ((up10.shift() >= .35) & (dv >= 20e6)).any(): continue
        x['atr'] = X.atr(x); run3 = ((c > c.shift()).astype(int).rolling(3).sum() == 3); hot = lambda k: (((up10 >= k) & run3).rolling(5).max() > 0); brk = (c < x.low.shift()) & (c.shift() >= x.low.shift(2)); live = (dv >= 20e6) & (c > 5) & (x.index >= T('2005-01-03')); b = {'o': -x.open.to_numpy(float), 'h': -x.low.to_numpy(float), 'l': -x.high.to_numpy(float), 'c': -c.to_numpy(float), 'a': x.atr.to_numpy(float), 'day': x.index.values.astype('datetime64[D]').astype(np.int64)}
        for g in G:
            sg = (hot(g[0]) & brk & live).to_numpy()
            if not sg.any(): continue
            z = run(b, sg, sabs=-x.high.rolling(g[1]).max(), X=-c.rolling(g[2]).mean(), hold=10)
            if len(z): R, k = price_R(z, b['day'], 'stock'); t, j, q = z[:, :3].astype(int).T; out.append(pd.DataFrame(dict(cfg=str(g), sym=s, d=-1, entry_date=x.index[j], exit_date=x.index[q], e=abs(z[:, 3]), r=z[:, 4], R=R, cost=k, rank=up10.to_numpy()[t], open=z[:, 6])))
            if g == G[0] and len(z): pools.append((x.index, b, np.flatnonzero(live.to_numpy())[:-1], len(z), (z[:, 4]/x.atr.to_numpy()[t]), -c.rolling(10).mean().to_numpy()))
    a = pd.concat(out, ignore_index=True); a = pd.concat([account(v, 10, 5) for _, v in a.groupby('cfg')]); base = a[a.cfg == str(G[0])].reset_index(drop=True); rng = np.random.default_rng(6); tw = []
    for _ in range(200):
        T0, T1, RR = [], [], []
        for ix, b, p, n, w, xx in pools:
            if len(p) < 5: continue
            t = np.sort(rng.choice(p, min(n, len(p)), replace=False)); sb = np.full(len(ix), np.nan); sb[t] = b['c'][t] - rng.choice(w, len(t))*b['a'][t]; z = run(b, t, sabs=sb, X=xx, hold=10)
            if len(z): T0.append(b['day'][z[:, 1].astype(int)]); T1.append(b['day'][z[:, 2].astype(int)]); RR.append(price_R(z, b['day'], 'stock')[0])
        t0, t1, r = map(np.concatenate, (T0, T1, RR)); o = np.argsort(t0, kind='stable'); tw.append(r[o][pick(t0[o], t1[o], 10, 5)].mean())
    return save('A6', 'Parabolic short', 'wide', a, base, str(G[0]), tw)
def btc(_):
    m = pd.read_parquet('data/raw/btc_5m.parquet'); out = []; G = list(product(('1h', '5min', '15min', '4h'), (14, 10, 20), (30, 25, 35))); tw = []
    for tf in ('1h', '5min', '15min', '4h'):
        d = m.resample(tf).agg(dict(open='first', high='max', low='min', close='last')).dropna(); d['atr'] = X.atr(d); day = d.index.values.astype('datetime64[D]').astype(np.int64); c = d.close
        L = dict(zip('ohlc', (d[k].to_numpy(float) for k in ('open', 'high', 'low', 'close')))) | dict(a=d.atr.to_numpy(float), day=day); S = dict(o=-L['o'], h=-L['l'], l=-L['h'], c=-L['c'], a=L['a'], day=day)
        for g in [x for x in G if x[0] == tf]:
            r = X.rsi(c, g[1]); lo, hi = g[2], 100 - g[2]; buy = ((r > lo) & (r.shift() <= lo)).to_numpy().copy(); sell = ((r < hi) & (r.shift() >= hi)).to_numpy().copy(); buy[:100] = sell[:100] = False; rr = r.to_numpy()
            for b, sg, op, d_, mid in ((L, buy, sell, 1, rr >= 50), (S, sell, buy, -1, rr <= 50)):
                z = run(b, sg, sdist=3*b['a'], X=np.where(op | mid, -INF, INF), hold=100)
                R, k = price_R(z, day, 'crypto'); j, q = z[:, 1].astype(int), z[:, 2].astype(int); out.append(pd.DataFrame(dict(cfg=str(g), sym='BTCUSD', d=d_, entry_date=d.index[j], exit_date=d.index[q], e=abs(z[:, 3]), r=z[:, 4], R=R, cost=k)))
                if g == G[0]:
                    rng = np.random.default_rng(3); tw.append([price_R(run(b, np.sort(rng.choice(np.arange(200, len(d) - 1), len(z), replace=False)), sdist=3*b['a'], X=np.where(op | mid, -INF, INF), hold=100), day, 'crypto')[0].mean() for _ in range(200)])
    a = pd.concat(out, ignore_index=True); return save('A7', 'Bitcoin RSI', 'btc', a, a[a.cfg == str(G[0])].reset_index(drop=True), str(G[0]), np.mean(tw, axis=0))

# ---------- the team's versions ----------
TM = dict(T1=('F1', 'market dip'), T2=('F3', 'breakout, 50 most traded'), T3=('F4', 'gap up'), T4=('F8', 'smooth leaders'), T5=('G2', 'growth after earnings'))
def team(key):
    import paper_r2, run as r2, run3; fam, nm = TM[key]; b = run3.bench('G2') if fam == 'G2' else run3.bench('G3'); O, H, L_, C_, A_ = b.np; A, Z = ('2010-07-01' if fam == 'G2' else '2005-02-01'), '2026-03-11'
    F = dict(b.F); F['mok'] = b.F['mok'].astype(bool); up = (b.F['mok'] == 1); grid, cfg, rl = (run3.GRID, (.1, -99, 20, 1), run3.rule) if fam == 'G2' else (r2.GRID, paper_r2.CFG[fam], r2.rule)
    def go(g, on=False):
        s, kw = rl(b.F if fam == 'G2' else F, fam, g); s = s[up.reindex(s.index)].reindex(s.index) if on else s; t = b.run(s, A, Z, **{k: v for k, v in kw.items() if k != 'd'}); i, j = t.t0.astype(int).to_numpy(), t.j.astype(int).to_numpy(); e = O[i, j]; r = np.maximum(kw['k']*A_[i-1, j], .005*e); return t.assign(cfg=str(g), d=1, e=e, r=r)[COL], s, kw
    a = pd.concat([go(g)[0] for g in grid[fam]], ignore_index=True); base, s, kw = go(cfg); rng = np.random.default_rng(7); q = {k: v for k, v in kw.items() if k != 'd'}; tw = [b.random(s, A, Z, rng, False, **q).R.mean() for _ in range(200)]; return save(key, nm + ' (team)', 'stock', a, base, str(cfg), tw, **(dict(mods=dict(M1=go(cfg, True)[0])) if fam == 'G2' else {}))
JOBS = [(manual, k) for k in C] + [(s0, 0)] + [(champ, k) for k in CH] + [(parabolic, 0), (btc, 0)] + [(team, k) for k in TM]
def safe(j):
    try: return j[0](j[1])
    except Exception: import traceback; return f'FAILED {j[0].__name__} {j[1]} ' + traceback.format_exc()[-700:]
if __name__ == '__main__':
    want = sys.argv[1:]
    with ProcessPoolExecutor(5) as ex:
        for m in ex.map(safe, [j for j in JOBS if not want or j[0].__name__ in want]): print(m, flush=True)
