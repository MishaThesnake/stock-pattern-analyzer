"""12 Mar - 18 Dec 2026 from the second source, opened once. Same code and settings."""
import lib; from run import *; import ast
from falcon import data
def long_panel():
    D = {t: x for t, x in data.stocks_long().items() if t not in ETF}; W = {k: pd.DataFrame({t: x[k] for t, x in D.items()}).sort_index() for k in ('open', 'high', 'low', 'close', 'volume')}; W = {k: v[W['close'].notna().sum(axis=1) > 300] for k, v in W.items()}; c = W['close']
    a = (c*W['volume']).rolling(250, min_periods=200).mean(); first = ~pd.Series(a.index.strftime('%Y%m'), a.index).duplicated(); el = (a[first].rank(axis=1, ascending=False) <= 50).reindex(a.index).ffill().fillna(False).astype(bool) & (c > 5)
    mk = c.pct_change(fill_method=None).clip(-.5, .5).where(a.shift() > 5e6).mean(axis=1).fillna(0).add(1).cumprod(); keep = el.columns[el.any()]; return {k: v[keep] for k, v in W.items()} | dict(elig=el[keep], mkt=mk)
if __name__ == '__main__':
    P = long_panel(); lib.panel = lambda kind: P; b = Bench('stock'); S = pd.read_csv('reports/round2_summary.csv').set_index('fam'); el = b.F['elig']; print('days to', b.days[-1].date(), '| group now:', [c for c in el if el[c].iloc[-1]]); T_ = {}
    for nm, per in (('2016 to 11 Mar 2026 (already seen, other source and list)', SPAN['stock'][1]), ('12 MAR TO 18 DEC 2026 (new)', ('2026-03-11', '2026-12-18'))):
        X = []
        print(nm)
        for f in ('F1', 'F3', 'F4', 'F8'):
            sc, kw = rule(b.F, f, ast.literal_eval(S.cfg[f])); t = b.run(sc, *per, **kw); X.append(t.assign(fam=f)); rng = np.random.default_rng(3); r = np.array([b.random(sc, *per, rng, True, **kw).R.mean() for _ in range(200)]); print('  ', f, f'{len(t)} trades, {100*(t.R > 0).mean():.0f}% wins, {t.R.mean():+.3f}R | random same days {np.nanmean(r):+.3f}R, at least as good {np.mean(r >= t.R.mean()):.0%}' if len(t) else 'no trades')
        t = pd.concat(X); lo, hi = ci(t); print('   ALL', f'{len(t)} trades, {100*(t.R > 0).mean():.0f}% wins, {t.R.mean():+.3f}R, total {t.R.sum():+.1f}R, 80% range {lo:+.3f} to {hi:+.3f}, best {t.R.nlargest(3).round(1).tolist()}, still open at the end {int((t.exit_date == b.days[-1]).sum())}')
    t.to_csv('reports/round2_last_look.csv', index=False); print(t.groupby('sym').R.sum().sort_values().round(1).iloc[[0, 1, 2, -3, -2, -1]].to_dict())
