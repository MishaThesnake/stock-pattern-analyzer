"""Attacks on G2 (growth surprise drift), the only round 3 family that passed: separate code, no giants, FTMO shares, halves, then the last look."""
import ast, sys
from run3 import *
from falcon import data
S = pd.read_csv('reports/round3_summary.csv').set_index('fam'); CFG = ast.literal_eval(S.cfg['G2']); SP = SPAN['G2'][1]; FT = {r['symbol'].replace('.', '-') for r in data.ftmo() if r['class'] == 'Equities'} - {'SAN'}
def show(nm, t): x = line(t); print(f"{nm}: {x['n']} trades, {100*(t.R > 0).mean():.0f}% wins, {t.R.mean():+.3f}R, 80% range {x['lo']:+.3f} to {x['hi']:+.3f}, without best 3 {x['less3']:+.3f}" if len(t) >= 20 else f'{nm}: {len(t)} trades, {t.R.mean():+.3f}R')
def rebuild():
    """G2 written again from the protocol text, one stock at a time, with plain loops and no shared code except the price panel."""
    W = panel('stock'); d = pd.read_parquet(EARN).sort_values('announced_at'); idx = W['close'].index; ev = []; px = {}
    for s in W['close'].columns:
        x = pd.DataFrame({k: W[k][s] for k in ('open', 'high', 'low', 'close', 'elig')}); pc = x.close.shift(); x['atr'] = pd.concat([x.high - x.low, (x.high - pc).abs(), (x.low - pc).abs()], axis=1).max(axis=1).where(x.high.notna()).rolling(20, min_periods=15).mean(); x['ma'] = x.close.rolling(50, min_periods=45).mean(); q = lambda n: x.close/x.close.shift(n) - 1; x['raw'] = .4*q(63) + .2*q(126) + .2*q(189) + .2*q(252); px[s] = x; seen = set()
        for e in d[d.ticker == s].itertuples():
            t = idx.searchsorted(pd.Timestamp(e.first_tradeable_session))
            if t >= len(idx) or t in seen or t == 0: continue
            seen.add(t); r = x.iloc[t]
            if r.elig and r.close >= 1.02*x.close.iloc[t-1] and e.eps_yoy_change >= .25 and e.revenue_yoy_change >= CFG[0] and r.raw == r.raw: ev.append((t, -r.raw, s))
    a, z = idx.searchsorted(pd.Timestamp(SP[0])), idx.searchsorted(pd.Timestamp(SP[1]), side='right') - 1; ev = sorted(v for v in ev if a <= v[0] <= z); held = {}; out = []; by = {}
    for t, r, s in ev: by.setdefault(t, []).append(s)
    for t in range(a + 1, len(idx)):
        busy = len(held); out_today = 0
        for s in list(held):
            h = held[s]; r = px[s].iloc[t]
            if not r.close == r.close: continue
            exit_at = r.open if h['leave'] else (min(r.open, h['stop']) if r.low <= h['stop'] else None)
            if exit_at is not None:
                if not h['leave'] and r.open > h['stop']: out_today += 1; h['gone'] = True
                nights = (idx[t] - idx[h['t']]).days; out.append((s, idx[h['t']], (exit_at - h['e'] - .0007*(exit_at + h['e']) - .00022*h['e']*nights)/h['r'])); del held[s]; continue
            h['n'] += 1; h['leave'] = h['n'] >= CFG[2] or (CFG[3] and r.close < r.ma)
        new = 0
        for s in by.get(t - 1, []) if t - 1 <= z else []:
            if new >= 3 or len(held) + out_today >= 8: break
            r = px[s].iloc[t]; A = px[s].atr.iloc[t-1]
            if s in held or not r.open > 0 or not A > 0 or 3*A >= .5*r.open: continue
            new += 1; R = max(3*A, .005*r.open); h = dict(t=t, e=r.open, r=R, stop=r.open - R, n=1, leave=False)
            if r.low <= h['stop']: out.append((s, idx[t], (-R - .0007*(2*r.open - R))/R)); out_today += 1; continue
            h['leave'] = 1 >= CFG[2] or (CFG[3] and r.close < r.ma); held[s] = h
    return pd.DataFrame(out, columns=['sym', 'entry_date', 'R'])
if __name__ == '__main__':
    b = bench('G2'); sc, kw = rule(b.F, 'G2', CFG); t = b.run(sc, *SP, **kw); show('G2 check years', t)
    x = t.merge(rebuild(), on=['sym', 'entry_date'], how='outer', suffixes=('', '2'), indicator=True); both = x[x._merge == 'both']; print('separate code:', dict(x._merge.value_counts()), 'largest gap in R', (both.R - both.R2).abs().max().round(4))
    show('without NVDA, TSLA, PLTR, MU, AMD, META', t[~t.sym.isin(['NVDA', 'TSLA', 'PLTR', 'MU', 'AMD', 'META'])]); print('best names', t.groupby('sym').R.sum().nlargest(5).round(1).to_dict())
    for nm, (a, z) in (('2017-2021', ('2017', '2021')), ('2022-Mar 2026', ('2022', '2026'))): show(nm, t[(t.entry_date >= a) & (t.entry_date <= z + '-12-31')])
    ok = b.F['close'].columns.isin(list(FT)); show('FTMO shares only, check years', b.run(sc.where(pd.DataFrame(np.tile(ok, (len(sc), 1)), sc.index, sc.columns)), *SP, **kw)); show('FTMO shares only, build years', b.run(sc.where(pd.DataFrame(np.tile(ok, (len(sc), 1)), sc.index, sc.columns)), *SPAN['G2'][0], **kw))
    c, q = rule(b.F, 'G2', CFG, True); u = b.run(c, *SP, **q); show('same days, any growth', u); show('only weak growth', b.run(c.where(sc.isna()), *SP, **q))
    import last_look; P = last_look.long_panel(); n = Bench3('stock', P, (.07, .022)); n.F = more(n.F) | earnings(n.F); s, q = rule(n.F, 'G2', CFG); l = n.run(s, '2026-03-11', '2026-12-18', **q); print('\nLAST LOOK 12 Mar-18 Dec 2026 (reports to 4 Sep)'); show('G2', l); print(l.groupby('sym').R.sum().round(2).sort_values().to_dict()); f = l[l.sym.isin(FT)]; show('FTMO shares', f); l.to_csv('reports/round3_last_look.csv', index=False)
