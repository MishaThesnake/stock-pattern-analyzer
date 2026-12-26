"""The same rules on what FTMO lists: its US shares, and coins (dead coins included, chosen by past dollar volume). Plus how concentrated Luk's profit is, and other-language checks on it."""
import sys; sys.path[:0] = ['.', 'research/lab', 'research/champions']
import numpy as np, pandas as pd
import rules as X, judge as J, run as R, stats as S
from falcon import data
from falcon.engine import COST
if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_columns', 40); t = pd.read_parquet('data/cache/champ_all.parquet'); t['cfg'] = t.cfg.astype(str); names = set(data.ftmo_stocks(data.stocks_long()).values()); rows = []
    for r in X.GRIDS:
        q = t[(t.rule == r) & t.sym.isin(names)]; b = q[q.cfg == X.NAMES[r][0]]; rows.append(dict(market='FTMO US shares', rule=r) | J.line(b) | dict(per_week=len(b)/((b.entry_date.max() - b.entry_date.min()).days/7) if len(b) > 1 else np.nan, grid_up=100*(q.groupby('cfg').R.mean() > 0).mean()))
    import survey_check as C
    W = {**data.crypto(False), **C.unseen()}; W = {s: d[['open', 'high', 'low', 'close', 'volume']].astype(float) for s, d in W.items() if len(d) > 320}; k = COST['crypto']; P = pd.DataFrame({s: d.close for s, d in W.items()}); V = pd.DataFrame({s: (d.close*d.volume).rolling(20).mean() for s, d in W.items()}); ret = P.pct_change(fill_method=None).clip(-.5, .5).where(V.shift() >= 50e6); line = (1 + ret.mean(axis=1).fillna(0)).cumprod(); on = X.ema(line, 9) > X.ema(line, 21); g = lambda n: P/P.shift(n) - 1; rs = (.4*g(63) + .2*(g(126) + g(189) + g(252))).where(V >= 5e6).rank(axis=1, pct=True); out = []
    for s, d in W.items():
        F = {h: X.prep(d, h) | dict(side=k['spread']/2 + k['comm'], swap=k['swap']/365) for h in (False, True)}
        for r in X.GRIDS:
            if r == 'PIVOT': continue          # coins do not gap at an open
            for cfg, a in X.orders(r, F[r == 'SHORT'], on.reindex(d.index).eq(True), rs[s].reindex(d.index)):
                q = X.trade(F[r == 'SHORT'], cfg, a)
                if q is not None: out.append(q.assign(rule=r, sym=s))
    c = pd.concat(out); c.to_parquet('data/cache/champ_crypto.parquet')
    for r in X.GRIDS:
        q = c[c.rule == r]; b = q[q.cfg == X.NAMES[r][0]]
        if len(b): rows.append(dict(market=f'coins ({len(W)})', rule=r) | J.line(b) | dict(per_week=len(b)/max(1, (b.entry_date.max() - b.entry_date.min()).days/7), grid_up=100*(q.groupby('cfg').R.mean() > 0).mean()))
    f = pd.DataFrame(rows); f.round(3).to_csv('reports/champions_ftmo.csv', index=False); print(f.round(3).to_string(index=False)); print('crypto costs', k, 'coins from', P.index[0], 'to', P.index[-1])
    p = pd.read_parquet('data/cache/champ_portfolio.parquet'); b = p[(p.rule == 'LUK') & (p.cfg == X.NAMES['LUK'][0])]; s = b.sort_values('R', ascending=False); tot = b.R.sum(); print(f'\nLUK: total {tot:+.0f}R; best 1% of trades {100*s.R.head(len(s)//100).sum()/tot:.0f}% of it, best 5% {100*s.R.head(len(s)//20).sum()/tot:.0f}%; without the best 1%: {s.R.iloc[len(s)//100:].mean():+.3f}R, without the best 5%: {s.R.iloc[len(s)//20:].mean():+.3f}R; average stop {100*b.width.mean():.1f}% of price'); print(s.head(8)[['sym', 'entry_date', 'exit_date', 'R', 'pct']].to_string(index=False)); G = p[p.rule == 'LUK'].groupby('cfg').R.agg(['size', 'mean']).round(3).reindex(X.NAMES['LUK']); G.to_csv('reports/champions_luk_grid.csv'); print(G.T.to_string()); print(J.crises(b).round(2).to_string(index=False)); print(b.groupby(b.entry_date.dt.year).R.agg(['size', 'sum']).round(1).T.to_string())
    y = b.assign(d=b.sig_date.dt.dayofweek).sample(frac=1, random_state=0); x = t[(t.rule == 'LUK at the close') & (t.entry_date >= '2005')]; print('entered at the close instead:', {k: round(v, 3) for k, v in J.line(x).items()})
