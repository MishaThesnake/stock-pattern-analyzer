"""Our four strategies with and without the three targets, 2025 to 18 Dec 2026, second price source. Asked by the owner 2026-12-20.
Not unseen for the entries: 2025 to 11 Mar 2026 was in the check years, and 12 Mar to 18 Dec 2026 was opened once before. The targets had not been run on 12 Mar to 18 Dec 2026. -> reports/round2_recent.csv"""
import sys; sys.path[:0] = ['.', 'research/round2']
import lib, last_look
P = last_look.long_panel(); lib.panel = lambda kind: P
from tp3 import *
if __name__ == '__main__':
    N = len(day); ftmo = F['elig'] & np.isin(F['elig'].columns, list(FT)); rows = []
    for who, el in (('FTMO shares', ftmo), ('all 50', None)):
        for nm, per in (('2025', ('2024-12-31', '2025-12-31')), ('1 Jan-11 Mar 2026', ('2025-12-31', '2026-03-10')), ('12 Mar-18 Dec 2026', ('2026-03-11', '2026-12-18')), ('all 2025-2026', ('2024-12-31', '2026-12-18'))):
            t = book(per, el=el); W = curves(t, N); i0, i1 = b.span(*per)
            for pn, plan in (PLANS[0], PLANS[4], PLANS[5]):
                R, V, n = change(t, W, plan); V = sorted(V, key=lambda v: v[0]); L, K, took = path(V, i0, min(i1 + 1, N), 4); e = 1 + .01*K; lo, hi = ci(t.assign(R=R)); top = np.sort(R)[::-1]
                f = pd.Series(R).groupby(t.fam.to_numpy()).mean().round(2).to_dict(); rows.append(dict(list=who, period=nm, plan=pn, trades=len(R), win=round(100*(R > .02).mean()), avg_R=R.mean().round(3), lo=round(lo, 2), hi=round(hi, 2), total_R=R.sum().round(1), best3=top[:3].sum().round(1), tp1=round(100*(n >= 1).mean()), open_at_end=int((t.t1 == N - 1).sum()), acct_trades=took, acct_pct=round(100*(e[-1] - 1), 1), acct_drop=round(100*(1 + .01*L - np.maximum.accumulate(np.maximum(e, 1))).min(), 1), by_family=f))
    G = pd.DataFrame(rows); G.to_csv('reports/round2_recent.csv', index=False); pd.set_option('display.width', 260, 'display.max_columns', 30, 'display.max_colwidth', 60); print(G.to_string(index=False)); c = P['close']['NVDA']; m = P['mkt']; i = m.index
    for a, z in (('2024-12-31', '2025-12-31'), ('2026-03-11', '2026-12-18')): print('market line', a, z, f'{100*(m.asof(T(z))/m.asof(T(a)) - 1):+.0f}%')
