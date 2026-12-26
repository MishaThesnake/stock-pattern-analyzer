"""Attacks 1 (price filter), 3 (survivors), 5 (fills), 7 (other markets), 9 (last look for A1). Each task rebuilds what it needs in a scratch folder."""
from common import *
import os, tempfile, inspect; os.chdir(ROOT)
from concurrent.futures import ProcessPoolExecutor
HERE = pathlib.Path(__file__).parent; TEAM = (('T1', 'F1'), ('T2', 'F3'), ('T3', 'F4'), ('T4', 'F8'), ('T5', 'G2'))
def r(id, test, t, **k): lo, hi, p = mci(t) if len(t) > 9 else (np.nan,)*3; return dict(id=id, test=test, n=len(t), R=t.R.mean() if len(t) else np.nan, lo90=lo, hi90=hi, p0=p, **k)
def setup(kind=None, nofilter=False):
    """The builder's modules with another stock panel (scratch cache)."""
    import lib, world, run3
    if kind or nofilter:
        tmp = pathlib.Path(tempfile.mkdtemp(prefix='falcon_audit_')); old = lib.panel; world.OUT = tmp
        if nofilter: s = inspect.getsource(old).replace("(W['close'] > 5)", "(W['close'] > 0)"); assert "> 0)" in s; lib.CACHE = tmp; exec(s, lib.__dict__); P = lib.panel('stock')
        elif kind == 'last': import last_look; P = last_look.long_panel()
        else: P = old(kind)
        lib.panel = lambda k: P if k in ('stock', 'mid') else old(k)
        if kind == 'last':
            C, V = P['close'], (P['close']*P['volume']).rolling(60, min_periods=20).mean(); q = lambda n: C.pct_change(n, fill_method=None); (.4*q(63) + .2*q(126) + .2*q(189) + .2*q(252)).rank(axis=1, pct=True).to_parquet(tmp/'rs.parquet')
    return lib, world, run3
def a1(world, mask=None, start='2005-01-03', sigf=None, extra=None, account_=True, **ch):
    import signals as X; from engine import run, price_R, account
    W, line, _ = world.load('stock'); out = []
    for s, d in W.items():
        if mask is not None and s not in mask: continue
        b = world.bars(d); sig, p = X.orders('A1', d, 'stock', d.rs, (10, 2.5, 5)); p |= ch; sig = sig & d.elig.to_numpy() & (d.index >= T(start))
        if sigf: sig = sig & sigf(d, b, p)
        if not sig.any(): continue
        z = run(b, sig, **p)
        if len(z): R, c = price_R(z, b['day'], 'stock'); t, j, k = z[:, :3].astype(int).T; out.append(pd.DataFrame(dict(sym=s, sig=d.index[t], entry_date=d.index[j], exit_date=d.index[k], e=z[:, 3], r=z[:, 4], R=R, cost=c, rank=d['rank'].to_numpy()[t], open=z[:, 6])))
    t = pd.concat(out, ignore_index=True); return account(t) if account_ else t
def teams(run3, mask=None, start=None, end='2026-03-11', only=None):
    import run as r2, paper_r2; b = run3.bench('G2'); F = dict(b.F); F['mok'] = b.F['mok'].astype(bool); out = {}
    for k, fam in TEAM:
        if only and k not in only: continue
        sc, kw = run3.rule(b.F, fam, (.1, -99, 20, 1)) if fam == 'G2' else r2.rule(F, fam, paper_r2.CFG[fam]); kw.pop('d', None)
        if mask is not None: sc = sc.where(pd.DataFrame(np.tile(sc.columns.isin(list(mask)), (len(sc), 1)), sc.index, sc.columns))
        t = b.run(sc, start or ('2010-07-01' if fam == 'G2' else '2005-02-01'), end, **kw); i, j = t.t0.astype(int).to_numpy(), t.j.astype(int).to_numpy(); t['e'] = b.np[0][i, j]; out[k] = t
    return out
def survivors(_):
    lib, world, run3 = setup(); P = lib.panel('stock'); C, E = P['close'], P['elig']; us = pd.read_parquet('data/cache/us_all.parquet', columns=['ticker', 'date']).groupby('ticker').date.max(); rows = []
    print('tickers in the stock file', len(us), '| that stopped trading before the last day', int((us < us.max()).sum()), '| known large names that failed or were bought, found in the file:', [s for s in ('LEH', 'BSC', 'MER', 'CFC', 'FNM', 'FRE', 'YHOO', 'SUNW', 'EMC', 'BRCM', 'TWX', 'WYE', 'SGP', 'CELG', 'AGN', 'TWTR', 'ATVI', 'SIVB', 'FRC') if s in us.index], flush=True)
    dd = {}
    for s in C: x = C[s].loc[E[s].idxmax():].dropna(); dd[s] = (x/x.cummax() - 1).min(); 
    dd = pd.Series(dd); end = pd.Series({s: C[s].dropna().iloc[-1]/C[s].loc[E[s].idxmax():].iloc[0] for s in C}); bad = set(dd[dd <= -.75].index); good = set(C) - bad; top = set(end.nlargest(18).index); rows = [dict(id='', test=f'names that later fell 75%+: {len(bad)} of {len(dd)}; the 10% with the biggest later gain: {sorted(top)}', n=0)]
    base = teams(run3); base['A1'] = a1(world); g = teams(run3, good); g['A1'] = a1(world, good); b_ = teams(run3, bad); b_['A1'] = a1(world, bad); w = teams(run3, set(C) - top); w['A1'] = a1(world, set(C) - top)
    for k in ('A1', 'T1', 'T2', 'T3', 'T4', 'T5'):
        t = base[k]; rows += [r(k, 'as tested', t), r(k, 'without the names that later fell 75%+ (one more layer of survivorship)', g[k]), r(k, 'only the names that later fell 75%+', b_[k]), r(k, 'without the 10% biggest later winners', w[k])]; rows.append(dict(id=k, test=f'full losses (-1.05R) that would erase the profit: {t.R.sum()/1.05:.0f}, that is {100*t.R.sum()/1.05/len(t):.0f} per 100 trades', n=len(t)))
    rng = np.random.default_rng(2); names = list(C)
    for k in ('A1',): v = [a1(world, set(rng.choice(names, len(names)//2, replace=False))).R.mean() for _ in range(20)]; rows.append(dict(id=k, test='random halves of the names, 20 draws: lowest / highest', n=20, R=np.mean(v), lo90=min(v), hi90=max(v)))
    v = [{k: t.R.mean() for k, t in teams(run3, set(rng.choice(names, len(names)//2, replace=False))).items()} for _ in range(20)]; v = pd.DataFrame(v)
    for k in v: rows.append(dict(id=k, test='random halves of the names, 20 draws: lowest / highest', n=20, R=v[k].mean(), lo90=v[k].min(), hi90=v[k].max()))
    return rows
def mid(_): lib, world, run3 = setup('mid'); return [r('A1', 'stocks ranked 51-200 by volume', a1(world))] + [r(k, 'stocks ranked 51-200 by volume', t) for k, t in teams(run3).items()]
def nofilter(_): lib, world, run3 = setup(None, True); return [r('A1', 'without the "price above 5" rule (it uses prices adjusted later)', a1(world))] + [r(k, 'without the "price above 5" rule (it uses prices adjusted later)', t) for k, t in teams(run3).items()]
def last(_):
    lib, world, run3 = setup('last'); rows = [r('A1', 'other price source, 2010 to 11 Mar 2026', (lambda t: t[(t.entry_date >= '2011') & (t.entry_date <= '2026-03-11')])(a := a1(world))), r('A1', '12 Mar to 18 Dec 2026 (seen for T1-T5, new for A1)', a[a.entry_date > '2026-03-11'])]
    u = teams(run3, None, '2026-03-11', '2026-12-18'); rows += [r(k, '12 Mar to 18 Dec 2026', t) for k, t in u.items()]; v = teams(run3, None, '2011-01-03'); return rows + [r(k, 'other price source, 2011 to 11 Mar 2026', t) for k, t in v.items()]
def fills(_):
    lib, world, run3 = setup(); rows = [r('A1', 'as tested', a1(world))]
    def through(x): return lambda d, b, p: np.r_[(b['l'][1:] < (np.asarray(p['lim']) - x*b['a'])[:-1]) | (b['o'][1:] < np.asarray(p['lim'])[:-1]), False]
    for x in (.01, .02, .05, .1, .2): rows.append(r('A1', f'limit fills only if the price goes {x} ATR below it', a1(world, sigf=through(x))))
    rows.append(r('A1', 'bought at the next open, no limit order', a1(world, lim=None)))
    allt = a1(world, account_=False); full = a1(world, lim=None, account_=False); 
    # one account that must choose its orders before it knows which ones fill
    import signals as X; W, _, _ = world.load('stock'); S = []; 
    for s, d in W.items(): sig, p = X.orders('A1', d, 'stock', d.rs, (10, 2.5, 5)); k = np.flatnonzero(sig & d.elig.to_numpy() & (d.index >= T('2005-01-03'))); S += [(d.index[i], -d['rank'].iloc[i], s) for i in k]
    S = pd.DataFrame(S, columns=['sig', 'r_', 'sym']).sort_values(['sig', 'r_', 'sym']); got = {(x.sym, x.sig): x for x in allt.itertuples()}; open_, keep = {}, []
    for day, g in S.groupby('sig'):
        open_ = {s: z for s, z in open_.items() if z > day}; room = 8 - len(open_)
        for x in [y for y in g.itertuples() if y.sym not in open_][:room]:
            t = got.get((x.sym, day))
            if t is not None: open_[x.sym] = t.exit_date; keep.append(dict(entry_date=t.entry_date, R=t.R, sym=x.sym))
    rows.append(r('A1', 'orders placed for the free places only, before knowing which fill', pd.DataFrame(keep))); n = S.groupby('sig').size(); rows.append(dict(id='A1', test=f'signals a day: median {n.median():.0f}, highest {n.max()}; share of days with more than 8: {(n > 8).mean():.3f}', n=len(S)))
    # triple swap and real FTMO rate already in range; worst case: double spread, 0.1 ATR stop slip, 0.1 ATR trade-through
    t = a1(world, sigf=through(.1)); st = (t.R + t.cost) < -.95; t['R'] = t.R - t.cost - st*.1/2.5; rows.append(r('A1', 'all together: 0.1 ATR trade-through, double spread, 0.1 ATR stop slip', t)); return rows
def metals(_):
    """A2 and B1 on OANDA prices, on palladium (listed by FTMO, never tested), and other readings of B1 and M4."""
    import signals as X; from engine import run, price_R, account; from falcon import data; import world; w = data.stooq(); rows = []
    def frame(x): d = x[['open', 'high', 'low', 'close', 'volume']].copy() if 'volume' in x else x[['open', 'high', 'low', 'close']].assign(volume=0.); d['atr'] = X.atr(d); d['rank'] = d.close/d.close.shift(126) - 1; [d.__setitem__(f'm{n}', d.close.rolling(n).mean()) for n in (50, 150, 200)]; return d
    def oanda(s): d = pd.read_parquet(f'data/raw/oanda_{s}_D.parquet').sort_values('time'); d.index = (pd.to_datetime(d.time, unit='s') + pd.Timedelta(hours=12)).dt.normalize(); d = d[~d.index.duplicated()]; return d[d.index.dayofweek < 5]
    def go(D, st, g, start='2005-01-03', end='2027', **ch):
        out = []
        for s, d in D.items():
            sig, p = X.orders(st, d, 'metal', np.nan, g); p |= ch; b = world.bars(d); sig = sig & (d.index >= T(start)) & (d.index <= T(end)); z = run(b, sig, **p)
            if len(z): R, c = price_R(z, b['day'], 'metal'); t, j, k = z[:, :3].astype(int).T; out.append(pd.DataFrame(dict(sym=s, entry_date=d.index[j], exit_date=d.index[k], e=z[:, 3], r=z[:, 4], R=R, cost=c, rank=d['rank'].to_numpy()[t])))
        return account(pd.concat(out, ignore_index=True)) if out else pd.DataFrame(columns=['entry_date', 'R'])
    base = {s: frame(w[s]) for s in world.FT_METAL}; oa = {s: frame(oanda(s)) for s in world.FT_METAL}; pd_ = {'XPDUSD': frame(oanda('XPDUSD'))}; rows.append(dict(id='', test=f"OANDA spans {[(s, str(d.index[0].date()), str(d.index[-1].date()), len(d)) for s, d in {**oa, **pd_}.items()]}", n=0)); m4 = dict(tp=(2, 4, 6), fr=(1/3, 1/3, 1/3), be=2., tabs=None, mid=None, tcap=np.inf); st0 = str(max(d.index[260] for d in oa.values()).date())
    for st, g in (('A2', (20, 2., 50)), ('B1', (20, 1., 1.))):
        rows += [r(st, f'Stooq, same start as OANDA ({st0})', go(base, st, g, st0)), r(st, 'OANDA prices', go(oa, st, g, st0)), r(st, 'PALLADIUM (OANDA), never used', go(pd_, st, g))]
    rows += [r('B1', 'M4 on Stooq', go(base, 'B1', (20, 1., 1.), **m4)), r('B1', 'M4 on OANDA', go(oa, 'B1', (20, 1., 1.), st0, **m4)), r('B1', 'M4 on palladium', go(pd_, 'B1', (20, 1., 1.), **m4))]
    for tp in ((1, 2, 3), (1.5, 3, 4.5), (2, 3, 4), (2, 4, 8), (3, 5, 7), (3, 6, 9)): rows.append(r('B1', f'M4 with parts at {tp}', go(base, 'B1', (20, 1., 1.), **(m4 | dict(tp=tp, be=float(tp[0]))))))
    for s in base: rows.append(r('B1', f'M4 {s}', go({s: base[s]}, 'B1', (20, 1., 1.), **m4)))
    t = go(base, 'B1', (20, 1., 1.), **m4); q = t.R.sort_values(); rows.append(dict(id='B1', test='M4 without its 10 best trades', n=len(t) - 10, R=q.iloc[:-10].mean()))
    # is it the pullback, or only holding metals in an uptrend with this exit? random entries on days with the same trend filter
    for st, g, ch, nm in (('B1', (20, 1., 1.), m4, 'B1 M4'), ('A2', (20, 2., 50), {}, 'A2'), ('B1', (20, 1., 1.), {}, 'B1')):
        real = go(base, st, g, **ch).R.mean(); rng = np.random.default_rng(8); m = []
        prep = {}
        for s, d in base.items():
            sig, p = X.orders(st, d, 'metal', np.nan, g); p |= ch; b = world.bars(d); e = d.close.ewm(span=20, adjust=False).mean(); tr = ((d.close > d.m50) & (e > e.shift(5)) & (d.close > e)) if st == 'B1' else ((d.close > d.m50) & (d.m50 > d.m150) & (d.m150 > d.m200) & (d.m200 > d.m200.shift(22))); pool = np.flatnonzero(tr.to_numpy() & (d.index >= T('2005-01-03'))); pool = pool[pool < len(d) - 1]; n = len(run(b, sig & (d.index >= T('2005-01-03')), **p)); w_ = (b['c'] - p['sabs'])[np.flatnonzero(sig)]/b['a'][np.flatnonzero(sig)] if 'sabs' in p else None; prep[s] = (b, p, pool, n, w_)
        for _ in range(400):
            a = []
            for s, (b, p, pool, n, w_) in prep.items():
                k = np.sort(rng.choice(pool, min(len(pool), int(1.6*n)), replace=False)); q = dict(p)
                if w_ is not None: sa = np.full(len(b['c']), np.nan); sa[k] = b['c'][k] - rng.choice(w_, len(k))*b['a'][k]; q['sabs'] = sa; q['tabs'] = np.full(len(b['c']), np.inf) if ch == {} else None
                z = run(b, k, **q); R = price_R(z, b['day'], 'metal')[0]; a.append(R[np.sort(rng.permutation(len(R))[:n])])
            m.append(np.concatenate(a).mean())
        rows.append(dict(id=st, test=f'{nm}: random entries in the same uptrend, same stop sizes and exits: average, and share at least as good', n=400, R=np.mean(m), p0=np.mean(np.array(m) >= real), hi90=real))
    return rows
def job(f): return globals()[f](0)
if __name__ == '__main__':
    which = sys.argv[1:] or ['survivors', 'mid', 'nofilter', 'last', 'fills', 'metals']
    with ProcessPoolExecutor(5) as ex: 
        for f, x in zip(which, ex.map(job, which)): print('\n' + f.upper()); pd.set_option('display.max_colwidth', 160); D = pd.DataFrame(x); show(D); D.round(4).to_csv(HERE/f'out_{f}.csv', index=False)
    import glob, shutil; [shutil.rmtree(p, ignore_errors=True) for p in glob.glob(tempfile.gettempdir() + '/falcon_audit_*')]
