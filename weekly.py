"""Weekly check of live paper results against the backtest. Usage: python weekly.py"""
import numpy as np, pandas as pd
from falcon import journal
MIN = 20
def dd(r): c = np.cumsum(np.insert(r, 0, 0., axis=-1), axis=-1); return (c - np.maximum.accumulate(c, axis=-1)).min(axis=-1)
def compare(live, back, seed=0):
    n = len(live); s = np.random.default_rng(seed).choice(back, (5000, n)); m, w, x = s.mean(1), (s > 0).mean(1), dd(s); a = live.mean()
    flag = f'too few trades to judge ({n}/{MIN})' if n < MIN else 'DRIFT: worse than 95% of backtest samples' if a < np.quantile(m, .05) or dd(live) < np.quantile(x, .05) else 'DRIFT: better than 95% of backtest samples' if a > np.quantile(m, .95) else 'in line'
    return dict(trades=n, live_win=round(100*(live > 0).mean()), test_win=round(100*w.mean()), live_avgR=round(a, 2), test_avgR=round(m.mean(), 2), live_ddR=round(dd(live), 1), test_ddR=round(np.median(x), 1), verdict=flag)
if __name__ == '__main__':
    t = pd.read_sql("select * from signals", journal.connect()); c = t[t.status == 'closed'].sort_values('exit_date'); b = pd.read_csv('reports/backtest_R.csv')
    print(f"# Weekly report, {pd.Timestamp.now():%Y-%m-%d}\n\nSignals {len(t)}, open {(t.status == 'open').sum()}, closed {len(c)}, never filled {(t.status == 'not filled').sum()}\n")
    if c.empty: print('No closed trades yet, so there is nothing to compare with the backtest.')
    else: print(pd.DataFrame([dict(setup=f'{s} {k}', **compare(g.R.to_numpy(), b[(b.strat == s) & (b.cls == k)].R.to_numpy())) for (s, k), g in c.groupby(['strat', 'cls'])]).to_string(index=False))
    import paper_gold
    print('\n## Gold paper trades (unproven rule, no real money)\n')
    try: con = journal.connect(); print(paper_gold.report(con, paper_gold.update(con)))
    except Exception as e: print('Could not update them:', type(e).__name__)
    import forward
    print('\n## Forward test: live paper results against the backtest\n'); print(forward.report(journal.connect()))
    import direction
    print('\n## Market direction forecasts\n'); [print('-', x) for x in direction.scoreboard(journal.connect())]
