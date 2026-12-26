"""All measurements and the ten marks, from the saved trades. Usage: judge.py  -> reports/validation/*.csv, data/cache/val/judged.pkl"""
import pickle, itertools
from concurrent.futures import ProcessPoolExecutor
from world import *
import stats as S
FIRST = {'A': 'AB'}; NULL = dict(E1=.0933, E2=.9667)          # E: earlier random tests, reports/champions_summary.csv, filled in below
def files(): return sorted(p for p in OUT.glob('*.pkl') if p.name[:3] in ('AB_', 'RS_'))
def closes(cls, base):
    if cls in ('stock', 'metal', 'index', 'crypto'):
        c = load(cls)[2]
        if set(base.sym) <= set(c): return c
    if cls == 'fx': from falcon import fx; return pd.DataFrame({s: (lambda b: b.set_axis(b.index - pd.Timedelta(days=1)))(fx.bars(fx.hourly(s), 'D')).close for s in base.sym.unique()})
    if cls == 'btc': return pd.read_parquet('data/raw/btc_5m.parquet').close.resample('D').last().to_frame('BTCUSD')
    d = pd.read_parquet('data/cache/us_all.parquet', columns=['ticker', 'date', 'close'], filters=[('ticker', 'in', sorted(base.sym.unique()))]); return d.drop_duplicates(['date', 'ticker']).pivot(index='date', columns='ticker', values='close')
def lines(cls, base):
    """Market line for the regimes: one for a class, or the pair's own for forex and Bitcoin."""
    if cls in ('fx', 'btc'): c = closes(cls, base); return {s: regimes(c[s].dropna()) for s in c}
    g = regimes(load('stock' if cls == 'wide' else cls)[1]); return {s: g for s in base.sym.unique()}
def news_days():
    f = pd.to_datetime(pd.read_csv('data/raw/fomc.csv').date); j = pd.date_range('2005-01-01', '2026-12-31', freq='WOM-1FRI'); return pd.DatetimeIndex(sorted({d + pd.Timedelta(days=k) for d in [*f, *j] for k in (-1, 0, 1)}))
def acc(t, key, cls): return account(t) if key[:1] in 'AB' and cls in ('stock', 'metal', 'index', 'crypto') else t          # the others are already limited
def stage1(p):
    """Trades one account could take for each setting, and the weekly table."""
    q = pickle.load(open(p, 'rb')); a = q['all']; a = a[a.cfg.map(a.groupby('cfg').size()) >= 1]; A = pd.concat([acc(v, q['strategy'], q['cls']) for _, v in a.groupby('cfg')], ignore_index=True) if q['strategy'][0] in 'AB' and p.name[:2] == 'AB' else a
    names = sorted(A.cfg.unique()); st, en = A.entry_date.min(), A.exit_date.max(); M = S.weekly(A, names, st, en); pickle.dump((A, M), open(OUT/f'st1_{p.stem}.pk', 'wb')); return p.stem, S.sharpe(M.to_numpy())
def cpcv(M, purge, groups=10):
    Xx = M.to_numpy(); g = np.array_split(np.arange(len(Xx)), groups); res = {i: [] for i in range(groups)}
    for c in itertools.combinations(range(groups), 2):
        bad = np.zeros(len(Xx), bool)
        for i in c: bad[max(0, g[i][0] - purge):g[i][-1] + 1 + purge] = True
        k = int(np.argmax(S.sharpe(Xx[~bad])))
        for i in c: res[i].append(Xx[g[i], k])
    P = [np.concatenate([res[i][j] for i in range(groups)]) for j in range(groups - 1)]; return np.array([x.sum() for x in P]), np.array([float(S.sharpe(x))*np.sqrt(52) for x in P])
def monte(r, R, n=10000, block=21, seed=0):
    r = np.asarray(r, np.float32); g = np.random.default_rng(seed); L = len(r); k = -(-L//block); dd, fin = [], []
    for _ in range(n//500): ix = (g.integers(0, L, (500, k))[:, :, None] + np.arange(block)).reshape(500, -1)[:, :L] % L; e = np.cumprod(1 + r[ix], axis=1); dd.append((e/np.maximum(np.maximum.accumulate(e, axis=1), 1) - 1).min(1)); fin.append(e[:, -1] - 1)
    dd, fin = 100*np.concatenate(dd), 100*np.concatenate(fin); m = len(R); b = 10; runs = []
    for _ in range(20):
        ix = (g.integers(0, m, (500, -(-m//b)))[:, :, None] + np.arange(b)).reshape(500, -1)[:, :m] % m; w = R[ix] <= 0; c = np.zeros(500, int); best = np.zeros(500, int)
        for i in range(m): c = np.where(w[:, i], c + 1, 0); best = np.maximum(best, c)
        runs.append(best)
    runs = np.concatenate(runs); return dict(mc_dd50=np.percentile(dd, 50), mc_dd95=np.percentile(dd, 5), mc_dd99=np.percentile(dd, 1), mc_loss=100*(fin < 0).mean(), mc_dd15=100*(dd < -15).mean(), mc_run50=np.percentile(runs, 50), mc_run95=np.percentile(runs, 95), mc_ret5=np.percentile(fin, 5), mc_ret50=np.percentile(fin, 50)), dd
def perf(t, C, risk=.01):
    """The basic measurements of a list of trades."""
    r = daily(t, C, risk); r = r[t.entry_date.min().normalize():t.exit_date.max().normalize()]; e = (1 + r).cumprod(); dd = e/e.cummax().clip(lower=1) - 1; R = t.R; w, l = R[R > 0], R[R <= 0]; y = max((r.index[-1] - r.index[0]).days/365.25, .1); ann = np.sqrt(len(r)/y); neg = np.sqrt((np.minimum(r, 0)**2).mean()); x = (R <= 0).to_numpy()[np.argsort(t.exit_date.to_numpy(), kind='stable')]; run = best = 0
    for v in x: run = run + 1 if v else 0; best = max(best, run)
    return dict(trades=len(t), total=100*(e.iloc[-1] - 1), cagr=100*(max(e.iloc[-1], 1e-9)**(1/y) - 1), pf=w.sum()/-l.sum() if l.sum() < 0 else np.nan, win=100*(R > 0).mean(), rr=w.mean()/-l.mean() if len(l) and l.mean() < 0 else np.nan, R=R.mean(), sharpe=r.mean()/r.std()*ann if r.std() > 0 else 0, sortino=r.mean()/neg*ann if neg > 0 else np.nan, maxdd=100*dd.min(), recovery=(e.iloc[-1] - 1)/-dd.min() if dd.min() < 0 else np.nan, per_week=len(t)/y/52.18, days=(t.exit_date - t.entry_date).dt.total_seconds().mean()/86400, losing_run=best, R2x=(R - t.cost).mean()), r
def job(a):
    p, sr, nall = a; q = pickle.load(open(p, 'rb')); A, M = pickle.load(open(OUT/f'st1_{p.stem}.pk', 'rb')); key, cls = q['strategy'], q['cls']; base = acc(q['base'], key, cls) if p.name[:2] == 'AB' else q['base']; nm = X.NAME.get(key) or q['name']; out = dict(id=key, name=nm, cls=cls, base=q['base_cfg'], settings=M.shape[1], signals=len(q['base']), first=str(base.entry_date.min().date()) if len(base) else '', last=str(base.exit_date.max().date()) if len(base) else '')
    if len(base) < 30: return dict(out, trades=len(base), R=base.R.mean() if len(base) else np.nan, verdict='TOO FEW'), {}
    C = closes(cls, base); m, r = perf(base, C); out |= m; out['lo90'], out['hi90'] = S.month_ci(base); out['lo80'], out['hi80'] = S.month_ci(base, q=(10, 90)); out['t'] = base.R.mean()/base.R.std()*np.sqrt(len(base))
    for d, k in ((1, 'long'), (-1, 'short')): x = base[base.d == d].R; out |= {k + '_n': len(x), k + '_R': x.mean()}
    yrs = (M.index[-1].end_time - M.index[0].start_time).days/365.25; F = 4 if yrs > 12 else 3; W = {}
    for k, anc in (('roll', False), ('anch', True)): w, pk = S.walk(M, A, 4, anc, F); W[k] = w; wk = S.weekly(w.assign(cfg='x'), ['x'], str(M.index[0].year + F) + '-01-01', M.index[-1].end_time).x; out |= {f'wf_{k}_n': len(w), f'wf_{k}_R': w.R.mean() if len(w) else np.nan, f'wf_{k}_sharpe': float(S.sharpe(wk.to_numpy()))*np.sqrt(52), f'wf_{k}_years': f"{(w.groupby(w.entry_date.dt.year).R.sum() > 0).sum()}/{w.entry_date.dt.year.nunique()}"}
    wy = W['roll'].groupby(W['roll'].entry_date.dt.year).R.agg(['size', 'mean', 'sum']) if len(W['roll']) else pd.DataFrame()
    pu = int(np.ceil(np.percentile((base.exit_date - base.entry_date).dt.days, 95)/7)) + 1; pt, ps = cpcv(M, pu); out |= dict(cpcv_up=int((pt > 0).sum()), cpcv_sharpe=np.median(ps), cpcv_lo=ps.min(), cpcv_hi=ps.max(), purge_weeks=pu)
    Z = M.loc[:, M.std() > 0]; out['pbo'] = 100*S.pbo(Z)['pbo']; out['white'], out['spa'] = S.spa(Z.iloc[:, :600], B=1000); x = M[q['base_cfg']].to_numpy(); d, _ = S.dsr(x, sr, nall); out |= dict(psr=100*S.psr(x), dsr=100*d, min_years=S.min_weeks(x)/52.18)
    g = A.groupby('cfg').R.agg(['mean', 'size']); g = g[g['size'] >= 20]; out |= dict(grid_up=100*(g['mean'] > 0).mean(), grid_med=g['mean'].median(), grid_min=g['mean'].min(), grid_max=g['mean'].max())
    mc, dd = monte(r, base.R.to_numpy()); out |= mc; tw = np.asarray(q['twins'], float); out |= dict(twin=tw.mean() if len(tw) else np.nan, twin_p=100*(tw >= base.R.mean()).mean() if len(tw) else np.nan)
    out['less5'] = base.R.sort_values().iloc[:-5].mean(); G = lines(cls, base); nd = news_days(); E = base.entry_date.dt.normalize(); st = pd.DataFrame([G[s].reindex([d - pd.Timedelta(days=1)], method='ffill').iloc[0].to_dict() if len(G[s]) and d > G[s].index[0] else {} for s, d in zip(base.sym, E)], base.index); rg = {}
    for k, z in dict(bull=st.trend == 'bull', bear=st.trend == 'bear', sideways=st.trend == 'sideways', high_vol=st.vol == 'high', low_vol=st.vol == 'low', news=E.isin(nd), no_news=~E.isin(nd)).items(): v = base[z.fillna(False).to_numpy(bool)].R; rg[k] = (len(v), v.mean() if len(v) else np.nan); out |= {k + '_n': len(v), k + '_R': rg[k][1]}
    bad = sum(rg[k][0] >= 30 and rg[k][1] < 0 for k in ('bull', 'bear', 'sideways', 'high_vol', 'low_vol')); by = base.groupby(base.entry_date.dt.year).R.agg(['size', 'mean', 'sum']); out['years_up'] = f"{(by['sum'] > 0).sum()}/{len(by)}"
    if np.isnan(out['twin_p']): out['twin_p'] = 100*NULLS.get(key, np.nan)
    mk = dict(m1=out['lo90'] > 0, m2=out['R2x'] > 0, m3=out['wf_roll_R'] > 0 and out['wf_anch_R'] > 0, m4=out['cpcv_up'] >= 8, m5=out['pbo'] < 20, m6=out['dsr'] >= 95, m7=out['grid_up'] >= 75, m8=out['twin_p'] < 5, m9=out['less5'] > 0, m10=bad <= 1); out |= mk; out['marks'] = sum(map(bool, mk.values())); out['failed'] = ' '.join(k for k, v in mk.items() if not v)
    out['verdict'] = 'TOO FEW' if len(base) < 100 else 'PROVEN IN HISTORY' if all(mk.values()) else 'PAPER TEST' if all(mk[k] for k in ('m2', 'm3', 'm7', 'm8', 'm9')) and out['lo80'] > 0 else 'REJECTED'
    mods = {}
    if q.get('mods'):
        h = T(HALF.get(cls, '2016-01-01')); b0 = base[['entry_date', 'R']]
        for k, v in q['mods'].items():
            v = acc(v, key, cls) if len(v) and p.name[:2] == 'AB' else v
            if len(v) < 20: mods[k] = dict(n=len(v)); continue
            mo = sorted(set(b0.entry_date.dt.to_period('M')) | set(v.entry_date.dt.to_period('M'))); ag = lambda t: t.groupby(t.entry_date.dt.to_period('M')).R.agg(['sum', 'count']).reindex(mo).fillna(0).to_numpy(); a_, b_ = ag(v), ag(b0); ix = np.random.default_rng(5).integers(0, len(mo), (4000, len(mo))); x1, x0 = a_[ix].sum(1), b_[ix].sum(1); win = np.mean(x1[:, 0]/np.maximum(x1[:, 1], 1) > x0[:, 0]/np.maximum(x0[:, 1], 1)); e1, e0 = v.entry_date < h, b0.entry_date < h
            mm, _ = perf(v, C) if 'e' in v else ({}, 0); mods[k] = dict(n=len(v), R=v.R.mean(), R2x=(v.R - v.cost).mean(), h1=v.R[e1].mean(), h2=v.R[~e1].mean(), base_h1=b0.R[e0].mean(), base_h2=b0.R[~e0].mean(), sure=100*win, better=bool(v.R[e1].mean() > b0.R[e0].mean() and v.R[~e1].mean() > b0.R[~e0].mean() and win >= .9), maxdd=mm.get('maxdd'), sharpe=mm.get('sharpe'), pf=mm.get('pf'), cagr=mm.get('cagr'))
    return out, dict(r=r, dd=dd[:10000], by=by, wf=wy, paths=ps, mods=mods, grid=g, agree=q.get('agree'), tw=tw)
_c = pd.read_csv('reports/champions_summary.csv').set_index('rule').null_p; NULLS = dict(D1=.61, A4=_c['KULL'], A5=_c['PIVOT'], E1=_c['LUK'], E2=_c['LAW'], E3=_c['VCP'], E4=_c['KELL'], E5=_c['SHORT'])
if __name__ == '__main__':
    Fs = files()
    with ProcessPoolExecutor(8) as ex:
        s1 = list(ex.map(stage1, Fs)); sr = np.concatenate([s for _, s in s1]); print('settings in this run', len(sr), flush=True); res = list(ex.map(job, [(p, sr, len(sr)) for p in Fs]))
    D = pd.DataFrame([o for o, _ in res]).sort_values(['id', 'cls']).reset_index(drop=True); D.round(4).to_csv('reports/validation/summary.csv', index=False); pickle.dump({(o['id'], o['cls']): x for o, x in res}, open(OUT/'judged.pkl', 'wb'))
    m = pd.DataFrame([dict(id=o['id'], name=o['name'], cls=o['cls'], change=k, **v) for o, x in res for k, v in x.get('mods', {}).items()]); m.round(4).to_csv('reports/validation/changes.csv', index=False); pd.DataFrame([dict(id=o['id'], cls=o['cls'], **x['agree']) for o, x in res if x.get('agree')]).round(4).to_csv('reports/validation/two_engines.csv', index=False)
    pd.concat([x['by'].assign(id=o['id'], cls=o['cls']) for o, x in res if x]).round(3).to_csv('reports/validation/years.csv'); pd.concat([x['wf'].assign(id=o['id'], cls=o['cls']) for o, x in res if x and len(x['wf'])]).round(3).to_csv('reports/validation/walk_forward.csv'); pd.concat([x['grid'].assign(id=o['id'], cls=o['cls']) for o, x in res if x]).round(4).to_csv('reports/validation/grid.csv')
    pd.set_option('display.width', 330, 'display.max_columns', 60, 'display.max_rows', 99); print(D[['id', 'name', 'cls', 'trades', 'R', 'lo90', 'pf', 'win', 'sharpe', 'maxdd', 'per_week', 'wf_roll_R', 'wf_anch_R', 'wf_roll_sharpe', 'cpcv_up', 'pbo', 'dsr', 'grid_up', 'twin_p', 'less5', 'marks', 'failed', 'verdict']].round(2).to_string(index=False)); print(m[m.better == True].round(3).to_string())
