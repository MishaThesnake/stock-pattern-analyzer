"""Higher-risk options for F1+F3+F4+F8 in one account: risk per trade x most trades open at once x daily limit x share list. Every start date: FTMO 2-Step (+10%, then +5%) within one year and within three (FTMO sets no time limit).
The 3% daily limit and a 6% second target are FTMO's newer Swing terms for selected countries (bought from 2026-12-17). Options to choose from, not a search for a best one. -> reports/round2_risky.csv"""
from odds import *
import sys; sys.path.insert(0, '.')
from falcon import data
FT = {r['symbol'].replace('.', '-') for r in data.ftmo() if r['class'] == 'Equities'} - {'SAN'}
RISKS = (.0025, .005, .0075, .01, .015, .02); CAPS = (4, 8, 12, 99)
def path(W, i, n, cap):
    """Running R at the low and the close of each day for an account opened at row i. A new trade is skipped when `cap` are already open."""
    L, K = np.zeros(n - i + 1), np.zeros(n - i + 1); ends = []; taken = 0
    for a, z, lo, cl in W:
        if a < i: continue
        if a >= n: break
        ends = [q for q in ends if q >= a]          # a trade that ends today still holds its place
        if len(ends) >= cap: continue
        ends.append(z); taken += 1; m = min(z + 1, n) - a; L[a-i:a-i+m] += lo[:m]; K[a-i:a-i+m] += cl[:m]
        if z + 1 < n: L[z+1-i:] += cl[-1]; K[z+1-i:] += cl[-1]
    return L[:-1], K[:-1], taken
def phase(L, K, goal, daily):
    low = np.minimum(L, K); prev = np.concatenate([[0.], K[:-1]]); bad = np.flatnonzero((low <= -.10) | (low <= prev - daily)); ok = np.flatnonzero(K >= goal); b = bad[0] if len(bad) else 10**9; k = ok[0] if len(ok) else 10**9
    return ('open', len(K)) if b == k == 10**9 else ('fail', b) if b <= k else ('pass', k)
if __name__ == '__main__':
    rows = []; N = len(day); ftmo = F['elig'] & np.isin(F['elig'].columns, list(FT))
    for who, el in (('FTMO shares', ftmo), ('all 50', None)):
        for yrs, per in (('2005-2015', SPAN['stock'][0]), ('2016-2026', SPAN['stock'][1])):
            t = book(per, el=el); W = sorted(curves(t, N), key=lambda x: x[0]); i0, i1 = b.span(*per); y = (i1 - i0)/252; print(who, yrs, f'{len(t)} trades, {len(t)/y/52.18:.1f} a week, {100*(t.R > 0).mean():.0f}% wins, {t.R.mean():+.3f}R', '80% range', np.round(ci(t), 3), 'by family', t.groupby('fam').R.agg(['size', 'mean']).round(3).T.to_dict(), flush=True)
            for cap, span in ((c, h) for c in CAPS for h in (252, 756)):
                starts = list(range(i0, i1 - span, 10)); P = {i: path(W, i, i + span, cap)[:2] for i in starts}; L, K, taken = path(W, i0, i1 + 1, cap); memo = {}
                for daily in (.05, .03):
                    for risk in RISKS:
                        res = []
                        for i in starts:
                            s, k = phase(P[i][0]*risk, P[i][1]*risk, .10, daily)
                            if s == 'pass':
                                j = i + k + 1
                                if j >= i + span: s = 'open'
                                else:
                                    if (j, i) not in memo: memo[j, i] = path(W, j, i + span, cap)[:2]
                                    s, q = phase(memo[j, i][0]*risk, memo[j, i][1]*risk, .06 if daily == .03 else .05, daily); k += q + 1
                            res.append((s, k))
                        e = 1 + risk*K; dd = (1 + risk*L - np.maximum.accumulate(e)).min(); f = lambda w: round(100*np.mean([s == w for s, _ in res])); d = [k for s, k in res if s == 'pass']
                        rows.append(dict(list=who, years=yrs, within=f'{span//252}y', cap='none' if cap == 99 else cap, daily=f'{daily:.0%}', risk=f'{risk:.2%}', most_at_risk='' if cap == 99 else f'{cap*risk:.1%}', trades=taken, passed=f('pass'), failed=f('fail'), still_open=f('open'), months_to_pass=round(np.median(d)/21, 1) if d else np.nan, pct_a_year=round(100*risk*K[-1]/y, 1), worst_drop=round(100*dd, 1)))
    R = pd.DataFrame(rows); R.to_csv('reports/round2_risky.csv', index=False); pd.set_option('display.width', 220); print(R[(R.list == 'FTMO shares') & (R.cap != 4) & (R.within == '3y') & (R.risk != '2.00%')].to_string(index=False)); print(R[(R.list == 'FTMO shares') & (R.daily == '3%') & (R.within == '1y') & (R.cap == 8)].to_string(index=False))
