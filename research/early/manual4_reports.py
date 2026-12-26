"""Writes reports/strategies/*.md from the manual4 result files. Every number is read from those files. Usage: python research/early/manual4_reports.py (after run, judge, unseen, manual4_core, manual4_compare)"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import pathlib
import numpy as np, pandas as pd
from manual4 import KEY, OUT, SYMS, SPLIT
R = pathlib.Path('reports'); D = R/'strategies'; D.mkdir(exist_ok=True); rd = lambda n: pd.read_csv(R/f'manual4_{n}.csv')
P, F, U, C, G, A, X = rd('picks').fillna({c: '' for c in KEY}), rd('walkforward'), rd('unseen'), rd('compare'), rd('gold'), rd('all').fillna({c: '' for c in KEY}), rd('regime')
r2 = lambda x: 'n/a' if pd.isna(x) else f'{x:+.2f}R'; pc = lambda x: f'{x:.0f}%'; name = lambda x: ', '.join(v for v in (x.tf, x.entry, x.a, x.b, x.c, 'exit: ' + x.exit) if v)
def md(h, rows): return '| ' + ' | '.join(h) + ' |\n|' + '---|'*len(h) + '\n' + '\n'.join('| ' + ' | '.join(map(str, x)) + ' |' for x in rows) + '\n'

COMMON_ENTRY = """Shared by every variant:
- Market eligible only after 260 bars of history. Signals use completed bars only; a market order fills at the next bar's open.
- A trade is rejected if the stop is closer than 0.5 ATR or further than 8 ATR, or if a position from the same variant and side is already open.
- "Level" exits also need at least 1R of room to the level.
- If stop and target fall inside one bar, the stop counts. Gaps through the stop fill at the open.
- Shorts are the same rules on mirrored prices.
- ATR = 14-bar average true range. A swing high or low needs 3 lower highs (or higher lows) on each side on the daily chart, and counts only after those 3 bars have closed."""
SIZE = "Position sizing: results are in R (1R = the amount risked), so they do not depend on size. Drawdown and yearly figures assume 0.5% risk a trade purely for illustration. The owner chooses the real size."

T = {
'Trend pullback': dict(file='1-trend-pullback.md', title='Trend-following pullbacks', defn='Enter in the direction of an established daily trend after price has retraced at least one daily ATR and then shows a reversal.',
 hyp='Trends may persist because large orders and opinions adjust slowly, and a retracement offers a nearer stop than chasing. This is a hypothesis (unvalidated), not something these tests confirmed.',
 cond='Daily higher high and higher low (both confirmed) with the close above the last swing low; optionally the weekly close above its 20-week EMA. Skipped when that structure is missing or broken.',
 entry='1. Daily uptrend as above. 2. The 10-bar 4H low is at least 1 daily ATR under the 60-bar high.\n3. Pullback area, each tested alone: any; 20 EMA; 50 EMA; broken swing high (old resistance as support); 38-62% Fibonacci of the last daily leg; demand zone (base of a daily candle with a body over 1.5 ATR).\n4. Trigger, each tested alone: A) rejection or engulfing candle; B) 4H close above the last minor swing high; C) limit order at that broken swing high, valid 12 bars.\nBaseline: buy the 4H close above the last daily swing high, no pullback.',
 stop='0.25 ATR beyond the lowest low of the last 10 four-hour bars. Baseline: 2 daily ATR.', exits='2R, 3R, 4R; last daily swing high; 5 ATR trailing stop; swing trailing stop; half at 2R with the rest trailed. Time limit 180 bars (about 30 trading days).',
 untested='momentum confirmations (RSI, MACD), a news filter (no event calendar with history), a separate overextension limit, 1-hour entries',
 q='Does entering a retracement beat entering the breakout?'),
'Breakout and retest': dict(file='2-breakout-retest.md', title='Breakout and retest', defn='Trade the exit from a range that was already defined by completed bars, either on the break or when price returns to the broken edge.',
 hyp='A range may collect stop orders beyond its edges, and a broken edge may hold because trapped traders exit there. This is a hypothesis (unvalidated).',
 cond='Range = highest high and lowest low of the last 30 or 60 completed bars. Width at most 5 or 8 ATR (30 bars) and 7 or 11 ATR (60 bars). At least two bars within 0.5 ATR of each edge.',
 entry='Five entries, each tested alone: intrabar break (stop order at the edge); close beyond the edge; strong close (body over 0.8 ATR, close in the top third); retest (limit at the edge, valid 12 bars, so never-retested breaks are missed trades); retest plus a bullish candle closing back above the edge.\nEach with and without the daily trend filter.',
 stop='1 ATR inside the broken edge. Retest plus candle: 0.25 ATR beyond the 3-bar retest low.', exits='2R, 3R, 4R; measured move (range height); 5 ATR trailing stop; swing trailing stop. Time limit 180 four-hour bars or 60 days.',
 untested='volume (OANDA volume is one broker\'s tick count, not market volume), a session filter, next higher-timeframe level as target, partial exits',
 q='Immediate break, close beyond, retest, or retest with extra confirmation?'),
'Mean reversion': dict(file='3-mean-reversion.md', title='Mean reversion', defn='Trade back toward the 20-bar average after price has stretched a measured distance from it. One entry only: no averaging down.',
 hyp='Short bursts may overshoot when liquidity is thin and then correct. This is a hypothesis (unvalidated).',
 cond='Tested with no regime filter, with ADX under 20, and with a flat average (moved under 0.5 ATR in 10 bars).',
 entry='Stretch, each tested alone: below the Bollinger band (20, 2); z-score under -2.5; RSI(14) under 30; over 2.5 ATR from the average.\nTrigger, each tested alone: at the stretch; after closing back inside; rejection candle; close above a minor swing high within 10 bars of the stretch.',
 stop='1 ATR under the signal bar (at the stretch) or 0.5 ATR under the 10-bar low (other triggers). Never the average itself.', exits='Back at the average (next open after the close reaches it); 1R; 2R; half at the average and half at 2R. Time limit 180 four-hour bars or 60 days.',
 untested='VWAP (no real volume), range middle and opposite boundary as targets, EMA as the mean, RSI and band settings other than the standard ones',
 q='Can a temporary stretch be told apart from a real regime change?'),
'Momentum pullback': dict(file='4-momentum-pullback.md', title='Momentum pullbacks', defn='After an unusually strong move, wait for a controlled correction and enter when the move resumes.',
 hyp='Strong moves may continue because information spreads gradually. This is a hypothesis (unvalidated).',
 cond='Impulse = a new 20-bar high that is either 4 ATR above the 10-bar low, or made with ADX over 25 and positive direction. It stays valid for 15 bars.',
 entry='1. Impulse as above. 2. At least 2 bars later the pullback has retraced 15-38%, 38-62% or 15-62% of the impulse (each tested alone). 3. Price is not more than 0.25 ATR above the old high, which avoids chasing.\n4. Trigger, each tested alone: close above a minor swing high; limit at that broken high; a completed bullish candle closing above the previous high; break of a 4-bar consolidation under 2 ATR tall.\nBaseline: buy the impulse bar itself.',
 stop='0.25 ATR beyond the pullback low. Baseline: 2 ATR.', exits='2R, 3R, 4R; impulse length projected from the pullback low; 5 ATR trailing stop; swing trailing stop. Time limit 180 four-hour bars or 60 days.',
 untested='MACD, RSI and rate of change as impulse definitions, higher-timeframe levels as targets, partial exits',
 q='Does waiting for the pullback beat entering the impulse?')}

ANSWER = {}
def answer(st):
    z = C[(C.strategy == st) & (C.period == '2005-2026')]; rows = [(x.entry, x.versus.replace('BASELINE ', ''), r2(x.better_by), f'{x.lo90:+.2f} to {x.hi90:+.2f}', 'better' if x.lo90 > 0 else 'worse' if x.hi90 < 0 else 'no clear difference') for x in z.itertuples()]; return md(['Entry', 'Compared with', 'Difference', '90% range', 'Reading'], rows)

def report(st):
    t = T[st]; p = P[P.strategy == st]; f = F[F.strategy == st]; u = U[U.strategy == st]; a = A[A.strategy == st]; trades = pd.read_parquet(OUT, filters=[('strategy', '==', st)]); trades[KEY] = trades[KEY].fillna(''); L = []
    L.append(f"# {t['title']}\n\n**Verdict: no validated edge. {int(p.PASS.sum())} of {len(p)} markets passed the pass marks fixed before testing.** Not used in the scan or the alerts.\n\nLabels: **[tested]** = measured here on our data. **[sourced]** = published by FTMO. **[assumed]** = my estimate. **[unvalidated]** = an idea, not shown to be true.\n")
    L.append(f"## 1. Exact definition\n{t['defn']}\n\n## 2. Hypothesis [unvalidated]\n{t['hyp']}\n\n## 3. Market conditions\n{t['cond']}\n\n## 4. Entry rules (written for longs)\n{t['entry']}\n\n{COMMON_ENTRY}\n\n## 5. Stop\n{t['stop']}\n\n## 6. Exits, each tested alone\n{t['exits']}\n\n{SIZE}\n")
    n = a.groupby(KEY).ngroups; by = a[a.trades >= 30].groupby('period').avgR
    L.append(f"## 7. Filters and indicators tested\n{n} configurations, all in `reports/manual4_all.csv`, losers included; effect of each setting in `reports/manual4_filters.csv`. " + '; '.join(f'{k}: {100*(v > 0).mean():.0f}% of those with 30+ trades made money, median {v.median():+.2f}R' for k, v in by) + f".\n\nNot tested: {t['untested']}.\n\n**{t['q']}** [tested, all variants pooled, after costs]\n\n{answer(st)}")
    L.append("## 8. Period\nOANDA hourly prices, January 2005 (gold April 2006) to 11 December 2026, built into 4-hour, daily (17:00 New York close) and weekly bars. Choice made on 2005-2016, judged on 2017-2026.\n")
    L.append("## 9-16. Results of the one pick per market, 2017-2026, after costs [tested]\n" + md(['', *p.sym], [[h, *[g(x) for x in p.itertuples()]] for h, g in (('Variant', name), ('9. Trades', lambda x: x.trades), ('10. Win rate (90% range)', lambda x: f'{pc(x.win)} ({x.win_lo:.0f}-{x.win_hi:.0f}%)'), ('11. Average win / loss', lambda x: f'{r2(x.avg_win)} / {r2(x.avg_loss)}'), ('12. Expectancy', lambda x: f'**{r2(x.avgR)}**'), ('90% range', lambda x: f'{x.lo90:+.2f} to {x.hi90:+.2f}'), ('13. Profit factor', lambda x: f'{x.pf:.2f}'), ('14. Max drawdown at 0.5% risk', lambda x: f'{x.maxdd:.1f}%'), ('Return a year at 0.5% risk', lambda x: f'{x.pct_yr:+.1f}%'), ('15. Before costs / double costs', lambda x: f'{r2(x.avgR_free)} / {r2(x.avgR_2x)}'), ('Random entries, same stop and exit', lambda x: r2(x.random)), ('16. 2017-2021 / 2022-2026', lambda x: f'{r2(x.half1)} / {r2(x.half2)}'), ('On 2005-2016, when chosen', lambda x: r2(x.picked_avgR)), ('Average holding', lambda x: f'{x.days:.1f} days'), ('Share of time in a trade', lambda x: f'{100*x.trades*x.days/3630:.0f}%'), ('Longest losing run', lambda x: x.lose_run), ('Passed', lambda x: 'yes' if x.PASS else 'no'))]))
    f2 = f[f.sym != 'ALL 4']; al = f[f.sym == 'ALL 4'].iloc[0]
    L.append("**Walk-forward** (every two years from 2013, choose again using only earlier data):\n\n" + md(['', *f2.sym, 'All four'], [['Trades', *f2.trades, al.trades], ['Win rate', *map(pc, f2.win), pc(al.win)], ['Expectancy', *map(r2, f2.avgR), f'**{r2(al.avgR)}**'], ['90% range', *[f'{x.lo90:+.2f} to {x.hi90:+.2f}' for x in f2.itertuples()], f'{al.lo90:+.2f} to {al.hi90:+.2f}']]))
    L.append("**The same picks on eight markets never used to choose them** (AUDUSD, USDCAD, USDCHF, NZDUSD, EURJPY, GBPJPY, EURGBP, XAGUSD; 2005-2026):\n\n" + md(['Pick from', 'Trades', 'Win rate', 'Expectancy', '90% range', 'Markets up'], [(x.picked_on, x.trades, pc(x.win), r2(x.avgR), f'{x.lo90:+.2f} to {x.hi90:+.2f}', f'{x.markets_up} of 8') for x in u.itertuples()]))
    y = []
    for x in p.itertuples(): q = trades[(trades[KEY] == [getattr(x, c) for c in KEY]).all(axis=1) & (trades.sym == x.sym)]; y.append(q.groupby(q.exit_date.dt.year).R.sum().rename(x.sym))
    y = pd.concat(y, axis=1).sort_index(); L.append("**Total R by year** (blank = no trade; 2005-2016 is the period used to choose):\n\n" + md(['Year', *y.columns], [(int(i), *['' if pd.isna(v) else f'{v:+.1f}' for v in r]) for i, r in zip(y.index, y.to_numpy())]))
    g = G[G.strategy == st]; z = X[(X.strategy == st)]; pick = z[z.regime.isin(['range (ADX<20)', 'trend (ADX>25)', 'high volatility', 'low volatility', 'with 200-day trend', 'against 200-day trend', 'long', 'short'])].pivot(index='regime', columns='period', values='avgR')
    L.append("## 17. Known weaknesses\n- The picks shrink or reverse on new data, the usual sign of a lucky choice among many variants.\n- Spreads are assumed (gold 0.03%, EURUSD 0.010%, GBPUSD and USDJPY 0.012%) [assumed]. Commission $5 a lot and swaps are FTMO's own for today [sourced], applied to all past years; real past swaps differed. I read the $5 as covering both sides.\n- OANDA prices, not FTMO's. Extra slippage in fast markets and news is not modelled, and there is no news filter.\n- 35 to 120 trades a pick is a small sample: a small edge could exist and not be detectable.\n- All variants share the same few markets, so their results are not independent.\n")
    L.append("## 18. Best markets and regimes [tested, all variants pooled, after costs]\n" + md(['Regime at entry', *pick.columns], [(i, *map(r2, r)) for i, r in zip(pick.index, pick.to_numpy())]) + "\nGold longs against random gold longs with the same stops and exits:\n\n" + md(['Chart', 'Period', 'Strategy', 'Random buys'], [(x.tf, x.period, r2(x.avgR), r2(x.random_avgR)) for x in g.itertuples()]) + "\nThese pooled tables were read after the fact. They describe where losses were smaller and are not trading rules.\n")
    (D/t['file']).write_text('\n'.join(L), encoding='utf-8', newline='\n')

if __name__ == '__main__':
    for st in T: report(st)
    print(*sorted(D.iterdir()), sep='\n')
