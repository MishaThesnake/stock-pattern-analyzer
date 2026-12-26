"""FINAL RULE (named before the hold-out was opened; it was already slightly negative on the build period).
Daily bars ending 17:00 New York, same settings on every market. Long: the close is above its 200-day average, below its 5-day average, and has fallen more than 2.5 ATR(20) in 5 days.
Short: the mirror image. Enter at the next open, stop 5 ATR away (fixed), leave at the next open after a close back beyond the 5-day average, or after 10 bars.
Skip a trade if expected cost (spread, commission, 5 nights of swap) is over 0.2R. At most 2 open trades share a currency (or group) in the same direction, 4 new trades a week, most stretched first.
Usage: python research/tudor-jones/rule.py   (writes trades.csv and holdout.csv)"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib import *
from build import revert
SIG, KW = revert('move', 200, 2.5), dict(k=5, how='ma5', maxb=10, per_leg=2, week=4, cap=.2, hold=5)

if __name__ == '__main__':
    W = load(end=None); FROM = '2019-01-01'; TO = str(max(m.idx[-1] for m in W.values()).date()); MID = pd.Timestamp(FROM) + (pd.Timestamp(TO) - pd.Timestamp(FROM))/2
    t = portfolio(W, SIG, frm=FROM, to=TO, **KW); s = stats(t, FROM, TO, MID); b = baseline(W, t, KW['k'], KW['how'], KW['maxb'], seeds=200, frm=FROM, to=TO)
    s |= dict(random=b.mean(), random_p95=np.percentile(b, 95), share_of_random_below=(b < s['avgR']).mean(), gross=(t.R + t.cost).mean(), open_at_end=int(t.open_at_end.sum()), markets=t.sym.nunique(), mid=str(MID.date()), end=TO)
    print(pd.Series(s).to_string()); g = lambda k: t.groupby(k).agg(trades=('R', 'size'), win=('R', lambda x: 100*(x > 0).mean()), avgR=('R', 'mean'), gross=('R', lambda x: (x + t.cost[x.index]).mean()), totalR=('R', 'sum')).round(3)
    for k in ('group', 'side', t.entry_date.dt.year.rename('year')): print(g(k).to_string())
    marks = {'1 trades a week 2 to 4, every year 60+': 2 <= s['per_week'] <= 4 and s['min_year'] >= 60, '2 avgR above 0 and 90% range above 0': s['avgR'] > 0 and s['lo90'] > 0, '3 above 0 at double costs': s['avgR_2x'] > 0, '4 both halves above 0': s['half1'] > 0 and s['half2'] > 0, '5 beats random': s['avgR'] > s['random']}
    for k, v in marks.items(): print('PASS' if v else 'FAIL', k)
    t[['sym', 'side', 'entry_date', 'exit_date', 'entry', 'stop', 'exit', 'R', 'cost', 'group', 'open_at_end']].to_csv(HERE/'trades.csv', index=False); pd.Series(s).to_csv(HERE/'holdout.csv', header=False)
