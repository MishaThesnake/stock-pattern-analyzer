"""Every check on S0. python research/lab/s0_run.py   -> reports/lab_s0_*.csv"""
import sys; sys.path[:0] = ['.', 'research/lab']
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from falcon import fx
from manual4 import costs
import s0, judge as J, stats as S
SEC = 'data/raw/second/'

def grid(sym): d = s0.one_hour(fx.hourly(sym)); return s0.both(sym, d)
def null(a):
    """Average R of BASE and of the luckiest configuration on no-edge twins of the four markets."""
    D, seeds = a; out = []
    for sd in seeds:
        r = np.random.default_rng(sd); t = pd.concat([s0.both(s, s0.shuffle(d, r)) for s, d in D.items()]); g = t.groupby('cfg').R.mean(); out.append((g[s0.BASE], g.max()))
    return out

def second(sym):
    m = pd.read_parquet(f'{SEC}histdata_{sym.lower()}.parquet').set_index('ts')[['open', 'high', 'low', 'close']]; m = m[~m.index.duplicated()].sort_index(); u = m.index.tz_convert('America/New_York').tz_localize(None); off = m.index.tz_localize(None) - u; m.index = u + pd.Timedelta(hours=7) - pd.to_timedelta((off == pd.Timedelta(hours=4)).astype(int), unit='h'); return m[~m.index.duplicated()]          # this copy runs one hour late during US summer time: before this fix the hourly returns matched only 0.4

def feeds(sym):
    """Second provider (HistData), same rules; and the stop-or-target order settled on 1-minute bars."""
    a = s0.one_hour(fx.hourly(sym)); m = second(sym); m = m[m.index.dayofweek < 5]; b = m.resample('1h', label='right').agg(dict(open='first', high='max', low='min', close='last')).dropna(); lo, hi = max(a.index[0], b.index[0]), min(a.index[-1], b.index[-1]); a, b = a[(a.index >= lo) & (a.index <= hi)], b[(b.index >= lo) & (b.index <= hi)]; j = a.join(b, how='inner', rsuffix='_b')
    q = dict(sym=sym, first=str(lo)[:10], last=str(hi)[:10], bars_oanda=len(a), bars_second=len(b), shared=len(j), close_gap_bp=1e4*((j.close - j.close_b).abs()/j.close).median(), close_gap_p99_bp=1e4*((j.close - j.close_b).abs()/j.close).quantile(.99), ret_corr=np.log(j.close).diff().corr(np.log(j.close_b).diff()), corr_shift_back=np.log(j.close).diff().corr(np.log(j.close_b).diff().shift(1)), corr_shift_fwd=np.log(j.close).diff().corr(np.log(j.close_b).diff().shift(-1)), high_gap_bp=1e4*((j.high - j.high_b).abs()/j.close).median())
    A, B = s0.both(sym, a), s0.both(sym, b); x, y = A[A.cfg == s0.BASE], B[B.cfg == s0.BASE]; same = x.merge(y, on=['short', 'entry_date']); q |= dict(base_oanda=x.R.mean(), base_second=y.R.mean(), n_oanda=len(x), n_second=len(y), same_entry=len(same), same_R_avg_gap=(same.R_x - same.R_y).mean())
    O, H, L_ = (m[k].to_numpy() for k in ('open', 'high', 'low')); mi = m.index; R = []; amb = 0          # 1-minute replay of the same entries
    for t in y.itertuples():
        g = -1 if t.short else 1; e, s = t.entry*g, t.stop*g; tp = e + 2*(e - s); i, k = mi.searchsorted(t.entry_date - pd.Timedelta(hours=1)), mi.searchsorted(t.exit_date); lo_, hi_ = (L_, H) if g > 0 else (-H, -L_); z = lo_[i:k] <= s; w = hi_[i:k] >= tp; a1, a2 = (z.argmax() if z.any() else 10**9), (w.argmax() if w.any() else 10**9); amb += int(a1 == a2 < 10**9)
        if min(a1, a2) == 10**9: R.append(t.R); continue
        px = min(s, (O[i+a1]*g if a1 else s)) if a1 <= a2 else max(tp, O[i+a2]*g if a2 else tp); R.append((px - e)/(e - s) - t.cost)
    q |= dict(minute_R=np.mean(R), same_minute=amb, changed=int((np.abs(np.array(R) - y.R.to_numpy()) > .05).sum())); return q, B.assign(feed='second')

def ticks():
    """Real gold spread from Dukascopy bid and ask."""
    out = []
    for mth in ('2016-06', '2020-03', '2021-09', '2024-06', '2026-03'):
        d = pd.read_parquet(f'{SEC}duka_XAUUSD_{mth}.parquet', columns=['timestamp', 'ask', 'bid']); s = 100*(d.ask - d.bid)/d.bid; h = d.timestamp.dt.tz_convert('America/New_York').dt.hour; hr = s.groupby(h).median(); out.append(dict(month=mth, ticks=len(d), median_pct=s.median(), p95_pct=s.quantile(.95), p99_pct=s.quantile(.99), best_hour=hr.min(), worst_hour=hr.max(), worst_hour_ny=int(hr.idxmax()), negative=int((s < 0).sum())))
    return pd.DataFrame(out)

if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_columns', 60, 'display.max_rows', 200); r3 = lambda d: d.round(3).to_string(index=False)
    with ProcessPoolExecutor(6) as ex:
        F = {s: ex.submit(feeds, s) for s in s0.SYMS}; TK = ex.submit(ticks); G = pd.concat(ex.map(grid, s0.SYMS), ignore_index=True); G.to_parquet('data/cache/lab_s0.parquet'); D = {s: s0.one_hour(fx.hourly(s)) for s in s0.SYMS}; N = np.array([x for y in ex.map(null, [(D, range(k*10, k*10 + 10)) for k in range(20)]) for x in y]); Q = [F[s].result() for s in s0.SYMS]; TK = TK.result()
    b = G[G.cfg == s0.BASE]; g = G.groupby('cfg').R.mean(); st, en = b.entry_date.min(), b.exit_date.max(); r = J.judge(G, s0.NAMES, st, en); p0, p1 = (N[:, 0] >= g[s0.BASE]).mean(), (N[:, 1] >= g.max()).mean(); sec = pd.concat([x[1] for x in Q]); sb = sec[sec.cfg == s0.BASE]; mk = J.marks(r, p0, {'10 second feed above 0': sb.R.mean() > 0}); out = r | dict(null_p_base=p0, null_p_best=p1, null_best_avg=N[:, 1].mean(), second_feed=sb.R.mean()) | mk; pd.Series(out).to_csv('reports/lab_s0_summary.csv'); print(pd.Series(out).to_string())
    f = pd.DataFrame([x[0] for x in Q]); f.round(4).to_csv('reports/lab_s0_feeds.csv', index=False); print('\nFEEDS'); print(f.round(4).T.to_string()); TK.round(4).to_csv('reports/lab_gold_spread.csv', index=False); print('\nREAL GOLD SPREAD, % of price'); print(TK.round(4).to_string(index=False))
    rows = [dict(slice=f'{s} {"sell" if h else "buy"}') | J.line(q) for (s, h), q in b.groupby(['sym', 'short'])] + [dict(slice=f'{a}-{z}') | J.line(b[b.entry_date.dt.year.between(a, z)]) for a, z in ((2005, 2009), (2010, 2014), (2015, 2019), (2020, 2026))]
    P = []          # regimes, measured on the day before entry
    for s, d in D.items():
        c = d.close.resample('1D').last().dropna(); v = np.log(c).diff().rolling(20).std(); vr = v.rolling(500, min_periods=100).rank(pct=True).shift(); ef = ((c - c.shift(20)).abs()/c.diff().abs().rolling(20).sum()).shift(); q = b[b.sym == s].copy(); k = q.entry_date.dt.normalize(); q['vol'] = vr.reindex(k, method='ffill').to_numpy(); q['eff'] = ef.reindex(k, method='ffill').to_numpy(); P.append(q)
    q = pd.concat(P); rows += [dict(slice=n) | J.line(q[m]) for n, m in (('calm market', q.vol < .33), ('normal volatility', q.vol.between(.33, .67)), ('high volatility', q.vol > .67), ('choppy 20 days', q.eff < .2), ('trending 20 days', q.eff > .4))]
    for n, kw in (('stop slips 0.1 ATR', dict(slip=.1)), ('stop slips 0.3 ATR', dict(slip=.3))): rows.append(dict(slice=n) | J.line(pd.concat([s0.both(s, d, only={s0.BASE}, **kw) for s, d in D.items()])))
    rs = np.random.default_rng(0); NO = []          # price noise: each high, low and close moved by a random 5% of ATR
    for s, d in D.items(): a = fx.atr(d).bfill().to_numpy()[:, None]; z = d.to_numpy() + rs.normal(0, .05, (len(d), 4))*a; NO.append(s0.both(s, pd.DataFrame(dict(open=z[:, 0], high=z.max(1), low=z.min(1), close=z[:, 3]), d.index), only={s0.BASE}))
    rows.append(dict(slice='5% ATR price noise') | J.line(pd.concat(NO))); R = pd.DataFrame(rows); R.round(4).to_csv('reports/lab_s0_slices.csv', index=False); print('\nSLICES, BASE'); print(r3(R)); c = J.crises(b); c.round(3).to_csv('reports/lab_s0_crises.csv', index=False); print(r3(c))
    K = G.groupby('cfg').apply(lambda t: pd.Series(dict(trades=len(t), win=100*(t.R > 0).mean(), avgR=t.R.mean(), before_costs=(t.R + t.cost).mean()))).reindex(s0.NAMES); K.round(4).to_csv('reports/lab_s0_grid.csv'); print(K.sort_values('avgR').round(3).iloc[[0, 1, 2, -3, -2, -1]].to_string())
    for i, n in enumerate(('trend', 'pullback', 'break', 'momentum', 'exit')): print(n, K.groupby([x.split('|')[i] for x in K.index])[['avgR', 'before_costs']].mean().round(3).to_dict('index'))
