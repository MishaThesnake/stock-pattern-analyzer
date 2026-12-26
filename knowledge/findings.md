# Findings

## The owner's earlier results (2026-12-20; code not available, NOT re-verified)
- RSI-2 dip: about +0.10R per trade on FTMO stocks, ~65% win rate, ~5-10% a year.
- Minervini trend template + 20-day breakout: ~30% win rate, profit in 5 of 6 data sets.
- Random entries in the uptrend matched breakouts on stocks and metals; breakouts beat random on crypto.
- Failed: Qullamaggie on daily data, parabolic short, every short. Episodic pivot not robust.
- Combined portfolio: ~+18-20% a year at 1% risk, max drawdown -17% to -21%.
- FTMO pass chance: 3-8% in 2 months, 21-37% in 4 months. 0% when gold AND Bitcoin were below their 200-day MA.
- Bitcoin RSI on 5m to 4h loses after costs.
- Past bug: the entry day's low was used as the stop to size a trade before that low was known.

## Risk per trade under FTMO 2-Step (2026-12-20: `python research/early/risk_options.py`, `reports/risk_options.csv`)
Live setups, crypto without hindsight and at half the stated risk, 2018-2026, a new start every 14 days. Replaces the older pass odds below.
- Both phases passed / failed within a year: 0.25% 10/0, 0.5% 15/2, 0.75% 35/21, 1% 32/48, 1.5% 32/68, 2% 18/82. The rest were still open.
- Above 0.75% the pass rate stops rising and failures climb, mostly from the 5% daily limit. Full-period worst drop: 0.5% -12%, 0.75% -18%, 1% -23%, 2% -41%.
- From 2011 (no crypto before 2018): 0.5% 8/8, 0.75% 18/21, 1% 17/34.

## Survey of 16 other swing strategies, and a correction to our crypto grade (2026-12-20: `survey.py`, `survey_check.py`, `pit_crypto.py`)
Usual published settings, not tuned. Pass marks were fixed first for `survey.py`; the crypto check was added after seeing a problem.
- CORRECTION: crypto trend +0.55R was flattered by hindsight: FTMO's list is today's surviving coins. Trading only the 30 most traded coins of each past day (delisted included): +0.25R by 20-day volume (426 trades, 26% wins, 90% range -0.05 to +0.57, second half +0.09) and +0.31R by 1-year volume (range -0.07 to +0.68). On all other liquid coins -0.01R. Grade A -> C (`reports/crypto_table.csv`). Older crypto figures in this file use the flattered list.
- Best alternative: Bollinger breakout on crypto (close crosses above 20-day average + 2 standard deviations, exit below the 20-day average, stop 2.5 ATR). Top-30 test: +0.28R to +0.34R, 33% wins, 90% range above zero, both halves positive, +0.16R or more at 2x costs. At 0.5% risk and 8 places: about +10% a year, worst drop -22% to -27%. Fails on all other liquid coins (-0.01R). Not adopted.
- Turtle 20-day breakout on crypto: +0.48R to +0.67R but worst drop -34% to -39%. Turtle 55-day: -50% or worse.
- Metals: MACD cross above 200-day +0.17R and passed on unseen 1970s-2005 data (+0.29R, second half negative): +1.5% a year, -13%. Same account: ours +1.5%, -14%. New 52-week high +1.20R on 63 trades, failed the unseen check.
- Stocks: 5%+ gap up on 2x volume and top 10% strength passed on FTMO stocks (+0.22R, +0.17R), failed on about 450 others (+0.04R, +0.03R, negative at 2x costs). All dip setups about zero. Indices: nothing passed.
- About 64 strategy and market pairs tried: some passes are luck.

## Are the rules too strict? (2026-12-20: `python research/early/loosen.py`, `python research/early/loosen_check.py`)
Each rule removed in turn (20 looser versions, so some look good by luck).
- The 20-day breakout is essential: without it crypto goes from +0.55R to -0.23R and metals from +0.57R to +0.11R. RSI-2 under 10 is essential for stocks (+0.07R to -0.02R).
- The other trend rules change little. Crypto 'above 50-day' and '30% off the low' almost never change a trade.
- Crypto with only breakout + above 50-day: 1,254 trades instead of 318, +0.32R, +9.0% a year but -36.9% drawdown (full rules +5.6%, -14.9%). 2x costs: +2.7% against +3.7%. No unseen data to confirm it.
- Stocks without 'above 50-day': FTMO 842 trades instead of 498, +0.11R instead of +0.07R. Unseen US stocks +0.034R instead of +0.024R, 90% range -0.003 to +0.071, -0.003R at 2x costs. Europe 0.00R instead of -0.03R.
  Better than the current rule in all three groups, but it narrowly missed the pass mark set beforehand (unseen US range above zero and positive at 2x costs). NOT adopted; the owner to decide.

## Results by number of rules passed (2026-12-20: `python rank.py build`, `reports/rank_table.csv`)
Same stop and exit, after costs, trades opened on days with exactly that many rules passed.
- Crypto trend: 7 of 7 = +0.55R, 31% wins, 318 trades. Every lower count lost 0.13 to 0.29R with 17-19% wins (1,246 to 3,113 trades each). Partial setups are F.
- Metal trend: 6 of 6 = +0.57R; 5 of 6 = +0.13R, 28% wins, 210 trades, range includes zero (C); 4 or fewer lost money (F).
- RSI-2 stocks (about 500 names): 4 of 4 = +0.03R (C); 3 or fewer lost 0.01 to 0.02R (D).

## Market direction (2026-12-20: `python direction.py`, `reports/direction.csv`)
8 markets, 1977-2026, about 72,000 overlapping daily calls per horizon. Yardstick: always call the usual direction so far (54.0% right over 5 days, 55.3% over 20).
- No signal beat it: 200-day average -0.9 points at both horizons, 12-month momentum 0.0/+0.2, 1-month momentum -2.7/-3.9, learned model -0.2/+0.1. All 90% ranges include zero or are below it.
- The model's confident calls (60%+) were right 62.1%/59.6%, the same as the usual-direction guess on those days (62.1%/59.8%).
- The scan logs a 5- and 20-day forecast per market in data/journal.db (table forecasts) and scores it later. No verdict before forecasts from 4 calendar quarters have finished. Do not trade on it.

## Team review of every setup (2026-12-20: `python research/early/verdict.py`, `reports/verdict.csv`)
33 setup/market pairs. Keep rule: account grows after costs and both halves are positive. 7 passed, then Simons, Munger and Tudor-Jones reviewed them.
Simons matched trade count and avgR on all 7 with separate code and found no look-ahead (stock signals by code reading only).
- KEPT: trend crypto (+0.55R, random +0.13R), trend metals (+0.57R, random +0.23R, lumpy), RSI-2 stocks (+0.07R, weak).
- WEAK, not scanned: 20 EMA pullback on metals (+0.12R, 0.0% a year at 2x costs).
- DISCARDED though it passed: trend stocks (random +0.12R, -6.4% a year at 2x costs, loses on the wider group and in Europe), Kotegawa indices (+0.2% a year, 164 trades), RSI divergence crypto (69 trades, negative without its best five).
- DISCARDED, failed the rule: the other 26, including Kotegawa on stocks (-0.1% a year). No wrong discard found.
- The engine halves risk on crypto, so account results quoted at 1% risk use 0.5% per crypto trade.
- Every keep's 2x-cost range includes zero, and at 1% risk every one scanned has had a drawdown beyond FTMO's 10% limit. Testing 33 pairs means some pass by luck.

## Long US stock test, 2011-2026 (2026-12-20, measured; REPLACES the shorter stock results below)
Commands: `python scripts/fetch_long.py`, `python stocks17y.py`, `python research/early/ftmolong.py`. 46 FTMO stocks, plus a wider group of about 500. Spreads assumed.
Stock rules had only been tested on Jul 2023 on, so 2011-Jun 2023 is unseen history. R is after costs.
- Kotegawa dip: FTMO stocks 0.00R unseen, +0.12R since Jul 2023; wider group -0.00R and +0.12R. No better than buying on random days over the full period. The old grade A was wrong: now C.
- RSI-2 dip: +0.07R on FTMO stocks, 65% wins, similar in both periods; +0.03R on the wider group. The 90% ranges include zero. Now C (was B).
- Trend breakout: +0.15R on FTMO stocks, but random uptrend days gave +0.12R, and the wider group lost 0.07R. The gain comes from which stocks are on the list (today's winners). Stays D.
- None of the six Velotrade setups has a clear edge on stocks (90% range above zero) in either group.
- Account at 1% risk, dips only: +2.4% a year, -41.4% max drawdown; 2x costs -1.1% a year.
- Bias: the list is today's companies, so failed ones are missing. Real results would probably be worse.
- FTMO odds since 2011 are far lower than the 2024-2026 odds: see `reports/ftmo_odds_long.csv`.

## 11 European FTMO stocks, 2002-2026 (2026-12-20, measured: `python scripts/fetch_eu.py`, `python research/early/eustocks.py`)
Same rules and costs as the US stocks. Nothing was tuned. R is after costs, 2011-2026.
- Kotegawa dip -0.05R (279 trades, 50% wins; 2002-2010 -0.05R). RSI-2 dip -0.03R (104, 64% wins). Trend -0.19R (230, 24% wins). Random days: -0.02, -0.03, -0.24.
- Under the grading rule that is D, D and F, so these stocks are NOT in the daily scan. The samples are small and the 90% ranges include zero.
- Best Velotrade setup: breakout retest +0.16R (351 trades), range includes zero, -0.09R at 2x costs, and negative on US stocks. Not an edge.
- The home-listing files run 1-8 days late. Filling the gap with US listings: Kotegawa alerts 78-86% correct, RSI-2 trigger 59-71% correct. Not good enough for RSI-2.

## Re-test with a new engine and FTMO's published costs (2026-12-20, measured)
Commands: `python backtest.py`, `python research/early/velotest.py`, `python research/early/ftmotest.py`. Tables in `reports/`.
Commission and swap are from ftmo.com. SPREADS ARE ASSUMED. Stocks are today's S&P 500 list from Jul 2023, so survivor-biased and short.
- Holding costs matter: long crypto swap is 30% a year, stocks/indices/metals about 8-10%. Index trend trades drop from +0.06R to -0.37R.
- Average R after costs: trend metals +0.57 (111 trades), trend crypto +0.55 (318), Kotegawa stocks +0.12 (2,358), RSI-2 stocks +0.06 (747).
- Losers after costs: trend stocks -0.09, trend indices -0.37, Kotegawa crypto -0.22, Kotegawa metals -0.09.
- Trend crypto was -0.46R before 2020, but on only 14 trades. Stock dips weakened after Oct 2025 (+0.21R to +0.03R).
- Random entries in the uptrend: stocks -0.04, metals +0.27, indices -0.39, crypto +0.16. Breakouts beat random on metals and crypto here.
- Original portfolio since Aug 2024 at 1% risk: +6.9% a year, -35.9% max drawdown; at 2x costs -8.4% a year.
- Six Velotrade page setups (long only): none combines a high win rate with a strong edge. Best: MA pullback on metals (+0.12R, 56% wins) and crypto (+0.09R, 51%).
- FTMO both phases within 60 days: best was 17% (trend metals+crypto plus stock dips, 2% risk) with 50% failing in the same 60 days. At 1% risk: 5% pass, 19% fail in 60 days; 51% pass, 49% fail within a year.
- That mix was chosen after seeing the results, its start dates overlap and it covers about 2 years, so treat its odds as optimistic.
- A grade built from chart features failed (A trend trades did worse than C). Grades now come from each setup's tested results.

## 20-year trend test, metals and crypto (2026-12-20, measured: `python research/early/trend20y.py`)
Metals from the Stooq world file, crypto from Binance (2017 on). 1% risk, crypto half. The world file has NO individual US stocks (checked twice).
- Metals 2006-2026: 111 trades, 34% wins, +0.57R, +2.7% a year, -20.6% max drawdown. 2x costs: +1.2% a year. Random entries: +1.5% a year.
- Metals+crypto: 374 trades, 30% wins, +0.47R, +5.3% a year, -17.4% max drawdown. 2x costs: +2.9%. Random entries: +1.7%.
- 2006-2017 +3.2% a year (metals only), 2018-2026 +8.2% a year.
- Lumpy: 2021 was +60.8% and 2025 +17.6%; five trades made 44% of total R. 2012-2019 was flat or negative every year.

## The owner's four-strategy manual on gold, EURUSD, GBPUSD, USDJPY (2026-12-20, measured: `manual4.py`, `research/early/manual4_core.py`, `research/early/manual4_compare.py`)
1,422 configurations, long and short, 4-hour and daily, 2005-2026, after costs. Chosen on 2005-2016, judged on 2017-2026 with pass marks committed first. Reports: `reports/strategies/`.
- 0 of 16 strategy and market pairs passed. Nothing from this test goes into the scan or alerts.
- The same 16 picks on eight markets not used to choose them (2005-2026): all 16 lost, -0.03R to -0.20R.
- Walk-forward 2013-2026, four markets together: momentum pullback +0.04R (range -0.12 to +0.20), breakout and retest -0.03R, mean reversion -0.08R, trend pullback -0.19R (range all below zero).
- Pullback entries were worse than simply buying the breakout (by 0.09 to 0.13R). Breakouts: waiting for the close beat an intrabar break by 0.21R, the retest added 0.05R, an extra candle took 0.06R away. All still lost on average.
- Waiting for a momentum pullback did not beat buying the impulse. ADX and flat-average filters did not rescue mean reversion.
- Gold longs made money in 2017-2026 (momentum and breakout about +0.25R), not in 2006-2016. Daily-chart random gold buys did better (+0.41 to +0.44R); on the 4-hour chart the strategies beat random by 0.10 to 0.14R. Seen after the fact, so not an edge yet.
- Trading against the 200-day trend was the worst regime for breakouts (-0.30 to -0.36R).

## Team search for 2-4 trades a week (2026-12-20: `research/PROTOCOL.md`, one folder per desk)
Pass marks committed first; 166 configurations on the build years, one final rule per desk, each run once on held-back years (2019 on; crypto Jul 2022 on). NOTHING PASSED.
- Stocks (Connors): when all US stocks together are oversold (RSI-2 under 20), buy the 6 strongest FTMO stocks, sell after 5 days. 2.9 trades a week, 54% wins, +0.07R, 90% range -0.001 to +0.139, +0.03R at 2x costs, beat all random runs. Rebuilt with separate code: 1,198 of 1,200 trades the same, range from +0.001. On the line, so unproven. Wider US list +0.025R, negative at 2x costs. Six trades open together; 2024 made +49R of +83R.
  FTMO 2-Step within a year (`reports/odds_connors.csv`): 0.5% risk 16% pass / 13% fail, 0.75% 31 / 41, 1% 27 / 62.
- Crypto (Kotegawa): ranked Bollinger breaks, long and short. Build +0.51R, held back 0.00R, 2.9 a week. The 2020-21 boom made the build result.
- Forex, metals, indices, energy, crops (Tudor-Jones): 60 configurations on 64 markets, 1 above zero on the build years. Final rule -0.03R held back. Breakouts, momentum and currency strength all lost after costs.
- Live setups on recent years (`python research/recheck.py live`; these years had been seen before): stock dips since 2019 +0.09R (272 trades, range +0.005 to +0.185), metals trend +0.47R (49, range -0.07 to +1.06), crypto trend since Jul 2022 +0.09R (229, range -0.30 to +0.47). Together the three trade about 1.7 times a week.
- These held-back years are now used up for this question. A new idea needs new data or paper trading.

## Champions' methods and the 4H/1H strategy (2026-12-20, measured: `research/lab/REPORT.md`)
Nothing passed. Do not re-run these.
- 4H trend + 1H pullback (48 versions, gold and 3 forex pairs, 2005-2026): -0.07R after costs, about 0 before costs, 0 of 48 up. Same answer in five engines, a blind rebuild and a second feed.
- US stocks mid-2005 to Mar 2026, fixed rules: Luk pullback +0.27R (-0.07 to +0.63), all of it from 3 of 311 trades; Kullamagi breakout -0.02R, Law first dip -0.05R, episodic pivot -0.06R, Kell wedge pop -0.08R, short the bounce -0.10R, VCP -0.11R.
- Luk's rule finds 13 trades in 20 years on FTMO's shares and loses 0.76R on coins: not usable there.
- Traps: beating random entries depends on giving the random account the same slot limits; low overfitting probability does not mean profit; if two settings give identical results, a switch is dead.

## Round 2: improved rules (2026-12-20, measured: `research/round2/`, terms in its `PROTOCOL.md`)
Main change: trade only the 50 most traded US stocks AS THEY WERE on each past date, wider stops (2-3 ATR), no profit target on runners, market filter. 8 families, 120 settings. R after costs and swap.
| Family | Build 2005-15 | Check 2016-Mar 2026 | New data Mar-Dec 2026 (second source, opened once) | Status |
|---|---|---|---|---|
| F1 market dip: market RSI-2 under 10, market above its 200-day; buy the 6 strongest, sell after 5 days, stop 2.5 ATR | +0.06R | +0.12R, 618 trades, 57% | +0.06R, 66 trades | paper candidate |
| F3 breakout: 20-day closing high, strongest 30%, stop 3 ATR, sell on a close under the 50-day | +0.05R | +0.32R, 415, 38% | +0.18R, 63 | paper candidate |
| F4 gap: opens 5%+ up on 2x volume and closes at or above the open, hold 60 days, stop 3 ATR | +0.26R (81 trades) | +0.35R, 145, 42% | +0.13R, 26 | paper candidate, few trades |
| F8 smooth leaders: each week the 3 best 6-month return / volatility, hold 20 days, stop 3 ATR | +0.09R | +0.18R, 414, 52% | +0.08R, 43 | paper candidate |
| F2 leader pullback, wide stop | +0.03R | +0.15R | not run | dropped: no better than buying leaders on random days (61% of random accounts as good), same trades as F3 |
| F6 metals runner | +0.81R | +0.89R, 53 trades | - | marks passed but 2025 made more than all the profit; 3 markets only |
| F5 crypto Bollinger, F7 quiet pullback | | +0.04R, +0.11R | | failed |
- F1+F3+F4+F8 together: 3.0 trades a week; 2005-15 +0.07R, 2016-Mar 2026 +0.21R, new months +0.11R (198 trades, 80% range -0.24 to +0.50; its 3 best trades exceed the whole profit).
- FTMO 2-Step within a year, pass/fail: 0.25% risk 5/2 (2005-15) and 20/0 (2016 on); 0.35% 14/16 and 39/7; 0.5% 43/42 and 31/62. Up to 32 positions open at once, so 0.5% each is already heavy.
- Independent rebuild: F1, F3 and F8 match on every trade. F4 was not rebuilt.
- Weak points: survivors only; these years were seen in other tests; stocks ranked 51-200 gained only 0 to +0.06R with ranges including zero; NVDA, TSLA, PLTR, MU and BA give a large share (without them F3 +0.15R, F8 +0.05R, F1 +0.09R, F4 +0.16R); flat from 2010 to 2015 for F1; FTMO spreads assumed.
- Lesson: doubling ALL costs rejected real slow edges in simulation; double only the uncertain part (spread, commission). us_all lacks AAPL and other early-alphabet names.
- These years, including Mar-Dec 2026, are now used up. Next evidence must be paper trades.

## Higher-risk options for round 2 (2026-12-20, `research/round2/risky.py`, `reports/round2_risky.csv`)
- FTMO-listed shares only: 2005-2015 +0.07R, 2.1 trades a week; 2016-2026 +0.22R, 2.5 a week. The list is today's, so these flatter.
- A limit on how many trades are open at once matters as much as risk per trade. Above about 8% total open risk, failures clearly outnumber passes in both periods.
- FTMO site, read 2026-12-20: 2-Step Swing accounts bought from 2026-12-17 by traders from selected countries (shown at checkout) have a 3% daily limit and a 6% second target. Older terms: 5% and 5%. With 3%, 0.5% risk and 8 open: 3-year pass/fail 32/67 and 47/44, against 36/6 and 82/4 with 5%.
- Live file against the second source, 12 Mar to 18 Dec 2026: 13 to 60 of the signals match per strategy. F4 all match; F8 only 13 of 42, mainly because SNDK has an unadjusted split in the live file and is dropped, and because top-3 ranks are close. Average is the same size: +0.11R over 203 trades.

## Breakeven stop after the first target (the owner's idea, 2026-12-20, `research/round2/breakeven.py`, `reports/round2_breakeven.csv`)
- FTMO shares, stop moved to the entry from the day after the target is reached, rest runs. Our rules +0.07R (2005-15) and +0.22R (2016-26). Breakeven at +1R: +0.05R and +0.22R; at +2R: +0.07R and +0.22R; at +3R: the same as our rules.
- 1% risk, 4 open, 5% daily limit, 3 years, pass/fail: our rules 44/46 and 76/19; +2R breakeven 44/28 and 76/19. Selling half at +2R as well: 44/16 and 73/14, with a lower average in 2016-26 (+0.18R).
- Only 11-16% of trades reach +2R. Same past years as before, so a comparison, not proof. The paper test keeps its original rules.

## Three take-profits, stop to the entry after TP1 (the owner's plan, 2026-12-20, `research/round2/tp3.py`, `reports/round2_tp3.csv`)
- A third sold at each target, FTMO shares. 2R/4R/6R: +0.08R (2005-15) and +0.18R (2016-26), against +0.07R and +0.22R for our rules. At 1% risk, 4 open, 5% daily limit, 3 years, pass/fail 46/16 and 70/12, against 44/46 and 76/19. With the 3% limit: 43/56 and 48/41, against 38/60 and 45/53.
- 1R/2R/3R: +0.05R and +0.15R, pass/fail 24/20 and 59/0. Trades reaching TP1, TP2, TP3 with 2R/4R/6R: 11-16%, 3-5%, 1-3%.
- It trades some profit in good years for fewer failed accounts. Seen years, nine plans compared, so small differences mean nothing.

## Our strategies in 2025 to 18 Dec 2026 (`research/round2/recent.py`, `reports/round2_recent.csv`)
- FTMO shares, 326 trades: our rules +0.16R (44% wins, 80% range +0.01 to +0.33), with targets at 2R/4R/6R +0.14R (46%). 2025: +0.20R and +0.17R. 12 Mar-18 Dec 2026: +0.13R (range -0.20 to +0.49) and +0.11R (-0.15 to +0.40).
- Breakouts, the type of the first live signals (AMD, CSCO, PLTR), made almost nothing: +0.03R, or -0.02R with the targets. Gap-ups made most of the average.
- Only the 12 Mar-18 Dec 2026 part was unseen when the four rules were first run on it, and it is used up now. The targets were chosen on 2005-Mar 2026.

## Round 3: nine different strategies from the 2026 leaders and published research (2026-12-20, `research/round3/`, `reports/round3_*.csv`)
Rules and pass marks were committed (c2afa9d) before any result. Our numbers on daily bars, not the traders' own rules. One of nine passed.
- PASS: G2 growth surprise drift. First session after a report closes 2%+ up, EPS growth 25%+, revenue growth 10%+; hold 20 days or until a close under the 50-day; stop 3 ATR. Build +0.22R (67 trades), check 2017-Mar 2026 +0.155R (158 trades, 47% wins, 80% range +0.04 to +0.27), random buys on the same days +0.02R. Written twice, same trades. FTMO shares +0.18R (97). Monthly correlation with F1/F3/F4/F8 at most 0.39.
- Weak spots: 2022 -0.24R, 2026 to March -0.26R. Stocks ranked 51-200 lost (-0.03R, 363 trades). Last look 12 Mar-18 Dec 2026: 22 trades, +0.11R, range -0.27 to +0.42, -0.16R without its three best. Only about 1.5 signals a month.
- The growth numbers add little that can be proven: rises after ANY report made +0.125R (520 trades), weak growth +0.11R. Looked at after the results, so a hindsight candidate, not a pass. It also fails on ranks 51-200.
- FAIL on check years: G3 growth leader pullback +0.03R, the same as random; G4 index pullback +0.06R, worse than random buys on those days (+0.08R); G8 panic without news +0.02R; G9 before earnings -0.01R.
- FAIL already on build years, check years not opened: G1 earnings gap (28 trades, under the 40 needed), G5 failed leader short -0.15R, G6 weak-market short -0.06R (both lost in every setting), G7 hidden strength -0.05R.
- In one account (FTMO shares, 2016-Mar 2026, 1% risk, 4 open, 5% daily, 3 years, pass/fail): four strategies 76/19, with G2 73/26, with any growth 81/14 (hindsight). The four already give 11 signals a month and a limit of 4 open takes only 2.3. With 8 open: 4.7 taken, 32/68. So the limit on open trades, not a lack of strategies, sets how many trades a month the account can take.
- All years are used up again. `paper_g2.py` tests it live.

## How FTMO's shares move on their own earnings (2026-12-20, `earnings_history.py`, `reports/earnings_moves.csv`, `reports/earnings_stats.csv`)
- 734 reports of 46 shares with a forecast, Nov 2022 to Dec 2026. First session after a profit beat: up 53%, average +0.9%. After a miss: up 32%, average -1.8%. Usual size 4.1-4.5% either way.
- A share's direction hardly repeats (first half against second half, correlation 0.19). The size does (0.52).
- Next 20 trading days after a first-session rise of 2%+: +3.4% (267); after a fall of 2%+: +1.8% (268); any 20 days: +2.1%. Not tested as a strategy here.
- Checks: 467 of 468 moves the same in the second price file. Forecasts are as Nasdaq shows them today, not proven to be what was known then.

## Buying before the report when good results are expected (the owner's idea, 2026-12-20, `research/round3/expected_good.py`, `reports/expected_good.csv`)
- 508 reports, Oct 2023 to Dec 2026. Expected = forecast EPS against the same quarter a year before. After estimated costs, held from the close before to the close after the report.
- Forecast 25%+ up: 101 reports, beat 75%, average -0.45% (80% range -1.7 to +0.7), up 49%, worst -29%. Forecast 10%+ up: -0.73% (193). Also a history of beats: -0.63% (49). All reports: -0.35%.
- Bought five sessions earlier: +0.32% for 25%+ up, range -1.6 to +2.4. Held 20 sessions more: +1.09%, against +1.57% for any stretch that long.
- No sign of an edge: the good news is usually in the price. Forecasts are as Nasdaq shows them today, so this is a check, not proof.

## Market trend rule (2026-12-21, `research/market_trend.py`, `reports/market_trend.csv`)
Rule tested: buy only when the market line is above its 200-day (T200) or 50-day (T50) average. Line: average US share, Bitcoin or gold. Terms fixed before the results; all years were seen before, and 18 checks were made, so one or two passes could be luck.
- Already had T200: F1 (+0.04R without it, +0.09R with), F3 (+0.09, +0.13), F4 (+0.17, +0.28), F8 (+0.10, +0.13), 2005-Mar 2026. Adding T50 on top did not pass for any of them.
- ADDED: G2 T200 +0.17R to +0.24R (225 to 168 trades, blocked -0.03R); single-stock dip T200 on FTMO shares +0.07R to +0.10R (498 to 433, blocked -0.12R; on the wide list +0.03R to +0.04R, too weak to pass there); crypto trend T50 (Bitcoin) +0.32R to +0.42R on the 30 most traded coins of the time (405 to 353, blocked -0.39R; on today's coins +0.55R to +0.62R, did not pass there).
- NOT ADDED: metals trend (its own rules already need an uptrend: T200 blocks 1 of 111) and gold pullback (T200 +0.25R to +0.35R, 15% as good by luck; its paper rules are frozen).

## Full validation of all 23 taught strategies (2026-12-21: `research/validation/`, report `reports/validation/report.html`)
23 strategies plus 6 team versions, 53 strategy-market pairs, 2,770 settings, 271 single changes, two engines, and a separate reviewer (`research/validation/audit/report.md`). Final verdicts: `reports/validation/final.csv`.
- PROVEN: none. PAPER TEST: A1 RSI-2 dip stocks +0.08R (plan on +0.05 to +0.07), T1 = F1 market dip +0.09R, T4 = F8 smooth leaders +0.13R (weak). WATCH ONLY: T2 = F3 breakout, T3 = F4 gap up, T5 = G2 growth, A2 Minervini on metals. All other taught strategies rejected; 13 of 23 lost in every market tested.
- The metals trend edge does not beat random buys in the same uptrend (27% of random sets did as well). The A+ in `LIVE` comes from the older table and does not know this.
- The stock file holds NO dead companies (4,530 of 4,530 still trade). Every stock result is flattered.
- A1, T1, T4 in one account, 8 places, 1% risk: 1.8 trades a week, 11% a year, Sharpe 0.83, worst drop -22%. Picked after seeing the results, so flattered. About half the trades are in FTMO shares.
- After correction for 45 tests the best p is 0.17. Changes marked better: 27 of 271, about what random filters give. The market trend filter is not shown to help.
- A fair random twin must use the rule's own trend days. Any-day twins are too easy.
- T2 and T4 correlate 0.74: one bet.

## Earlier high just above the entry (22 Dec 2026, research/validation/resistance.py)
- Split past trades by the gap from entry to the 250-day high (last 5 days left out), in R.
- Smooth leaders (T4): high within 0.5R above +0.04R (225 trades) vs +0.16R for the rest; 91% of resamples worse. Suggestive, not proven (6 strategies tested).
- Breakout (T2): no difference. Market dip (T1): small, unclear. Gap up (T3): worse but only 19 trades. RSI-2 dip (A1): only 5 trades in that zone.
- Decision: no rule change. Alerts now show the nearest earlier high and its distance in R; the forward test will tell.

## Chart footprints (22 Dec 2026, falcon/footprint.py, research/validation/footprint_test.py)
- Selling footprint: 1.5x+ volume day closing in its bottom 40% or down 2%+ from the open; zone body top to high. Buying footprint: the mirror. Dropped once a close goes through.
- Selling footprint within 0.5R above: breakout (T2) worse, +0.06R vs +0.20R (186 trades, 85% of resamples worse); smooth leaders no difference; market dip slightly better.
- Buying footprint within 0.5R below: dip buys better, A1 +0.13 vs +0.05, T1 +0.14 vs +0.07 (92%), T4 +0.21 vs +0.11 (84%).
- 12 comparisons, none decisive. No rule change; alerts show both footprints.

## TradingView cross-check (22 Dec 2026, pine/*.pine, research/validation/tv_check*.py)
Same rules run in TradingView (in the browser) and in our Python on our data, one stock each:
- RSI-2 dip, V 2018-2025: 10/10 same entry and exit days.
- Gap up, AMD 2014-2026: 10/10 same entry days, 9/9 closed trades same exit.
- Breakout, V 2022-2025: 10/15 same entry; rest 1-4 days apart at market-filter edges.
- Smooth leaders, V 2017-2025: 11/16 same entry; rest near the 1.95 cutoff.
- Market dip, V 2025-26: mostly 1 day apart (our US500 index vs TradingView SPX hit RSI-2 < 10 on different days).
Differences come from data (index used, dividend adjustment), not the engine. The engine is confirmed.
Not tested in TradingView: the 50-stock strength ranks (Pine is single-chart).

## Doing the opposite of every strategy (25 Dec 2026)
All 50 strategy/market tests flipped trade by trade, costs paid again (opposite.py): no opposite is usable. 28 lose both ways.
CORRECTION the same day: shorting crypto 10%+ under its 25-day average first showed +0.12R (3,113 trades). That was false. engine.py lets a new trade open at the open of a day on which the old one was still open and closed later that day, which cannot be known live. Traded as it could be live (short_live.py): 2,215 trades, -0.005R, 46% wins. Its paper test was not started.
Effect of the same fault elsewhere (same_day.py, reports/validation/same_day.csv, drops every same-day re-entry): only the Kotegawa rows and small samples move by more than 0.05R. Paper-test strategies: RSI-2 dip 0.076 to 0.086, market dip 0.089 to 0.086, smooth leaders 0.128 to 0.087. The last two run on round2/lib.py, which blocks the impossible entries, so their same-day re-entries are legitimate ones after a sale at the open and the original figures stand. No verdict changed.
Rule for later: any new test must not reuse a slot on the day a trade closes after the open.
Shorting stocks at a 1-year high (the owner's idea): -0.13R, the same as random shorts.

## Shorting at an all-time high (25 Dec 2026)
The owner's idea, 174 US shares, 2007-2026, costs included (research/validation/ath_short.py, reports/validation/ath_short.csv). Four versions (first new high, high after 6 months without one, heavy-volume rejection at the high, stretched 6%+ above the 50-day average) x four exits: all 16 lose, -0.07R to -0.32R, every 90% range below zero, and no better than random shorts beyond luck. With the fixed trade's own stop and target: -0.25R, 28% wins, 2,589 trades. Without failed companies shorts look somewhat too bad.
After an all-time high a share still rose +0.98% on average in 20 days (any day: +1.41%): a slower rise, not a fall.

## QuantConnect check, failed companies included (25 Dec 2026)
quantconnect/falcon_check.py on QuantConnect's US data (listed and delisted), 50 most traded shares, 2005 to 11 Mar 2026, our costs. Average per trade, ours -> theirs:
- RSI-2 dip: +0.076R, 67% of 611 -> +0.103R, 68% of 680. HOLDS.
- Market dip: +0.089R, 57% of 1,260 -> +0.103R, 57% of 1,224. HOLDS. Same rule on shares ranked 51-200 in our own data: +0.079R, 56% of 1,272.
- Smooth leaders: +0.128R, 51% of 866 -> +0.049R, 47% of 941, spread of R 1.13: could be luck. NOT confirmed. Part of the drop is the market line (SPY instead of our own average; in our data 2014-2026 the S&P lowers it from 0.159 to 0.114).
Differences: SPY is the market line; their fills and volume data. First RSI-2 run had an SPY 200-day filter our rule lacks: +0.129R, 70% of 584 (our data split afterwards: +0.10R with the market up, -0.01R down). Seen after the fact, so an idea to paper test, not a rule.
Frequency: the two dips give 1.7 trades a week on average, but in clusters: 62% of weeks have none. The target was 3-4 a week; not reached.

## Third strategy search on QuantConnect (25 Dec 2026)
Rules and pass marks committed first (1a3a1f0, quantconnect/PROTOCOL_third_strategy.md), one run, 233 share series of which 167 end over a year before the last day (left the top 50 or delisted). Simulator matches our engine on all 2,371 trades of DIP, BRK and GAP. R per trade after costs: Mar 1999-2004 (never seen before) / 2005-15 / 2016-Mar 2026.
- PASS DOWN3 (3 lower closes in a row in a strong uptrend; out above the 5-day average or after 10 days; stop 2.5 ATR): +0.046R, 66% of 2,519, 1.8 a week; +0.054 / +0.047 / +0.042; strict lower bound +0.008. Small edge: higher real costs could remove it.
- PASS GAP (our F4, until now WATCH ONLY): +0.353R, 44% of 301, 0.2 a week; +0.299 / +0.212 / +0.448; strict lower bound +0.034. Few trades.
- PASS again DIP (control): +0.111R, 58% of 1,494; +0.126 in the unseen years.
- FAIL: breakout +0.091R (2005-15 -0.024), 12-month momentum +0.070R, turn of the month +0.056R, 52-week high +0.014R, low close +0.012R, weekly losers -0.004R.
Frequency in our own data, same share in the same week counted once: RSI-2 + dip 1.55 a week (62% of weeks empty); with DOWN3 and GAP 3.0 (28% empty). RSI-2 shares 53% of its trades with DOWN3. FTMO's shares only, since 2023 (today's list, so hindsight): dip 1.4, DOWN3 1.3, GAP 0.2 a week.
QuantConnect's public leaderboard ranks on 3 months of results; none of its strategies was tested.
- Late or worse entries (research/validation/late_entry.py, our own data 2005 to Mar 2026): median hold DOWN3 3 trading days, dip 5, GAP 58. Paying 0.25% more than the open: DOWN3 +0.045 -> 0.000R, dip +0.089 -> +0.050R, GAP +0.315 -> +0.287R. Filled at that day's close, trades alive after day one: DOWN3 +0.051 -> +0.025, dip +0.090 -> +0.071, GAP +0.321 -> +0.264. So DOWN3 has no room for a poor fill.

## Shorting a zone that rejected price several times (25 Dec 2026)
The owner's idea, 174 US shares, 2007 to Mar 2026, costs included, today's companies only (research/validation/zone_short.py, reports/validation/zone_short.csv). Rules fixed before one run: 2+ or 3+ swing highs in the past year within 1 ATR of today's high, each followed by a 2+ ATR fall, with or without a weak close that day.
- All 16 versions lose, -0.09R to -0.26R, no better than random shorts. With one fixed stop and target: -0.26R, 26% wins.
- 20 days after the touch: lower 42-43% of the time, average +1.2% (any day 44%, +1.4%). The zone slows the rise slightly; it does not reverse it.
- V itself: turned down from 441.41 (5 Nov) and 441.49 (9 Dec, then a low of 412.56 on 16 Dec), then closed above the zone at 447.41 on 24 Dec.

## Eight QuantConnect swing rules, failed companies included (25 Dec 2026)
QuantConnect run "Emotional Yellow Green Caribou", Mar 1999 to 11 Mar 2026, 233 series (167 ended early), rules and pass marks fixed first in research/quantconnect/PROTOCOL_new_rules.md (commit fddd39a). Not reviewed by Munger. R after costs; three periods are 1999-2004, 2005-15, 2016-Mar 2026.

| Rule | n | per week | win | R | three periods | low strict / plain | random R, beats | 0.25% worse entry | verdict |
|---|---|---|---|---|---|---|---|---|---|
| STOCH strong-stock pullback | 2274 | 1.61 | 46% | +0.096 | +0.076 +0.076 +0.123 | -0.002 / +0.036 | -0.016, 100% | +0.060 | PAPER TEST |
| SQZ squeeze breakout | 1137 | 0.81 | 31% | +0.043 | +0.018 +0.011 +0.084 | -0.107 / -0.052 | -0.002, 100% | +0.002 | rejected |
| BOLL Bollinger dip | 262 | 0.19 | 48% | +0.010 | +0.017 -0.052 +0.078 | -0.152 / -0.083 | -0.024, 92% | -0.038 | rejected |
| CLEN smooth climbers | 728 | 0.52 | 33% | +0.010 | +0.043 -0.129 +0.151 | -0.173 / -0.102 | +0.015, 48% | -0.022 | rejected |
| LOW10 weak close | 4644 | 3.29 | 46% | +0.005 | +0.008 -0.006 +0.014 | -0.068 / -0.038 | -0.027, 100% | -0.049 | rejected |
| BAND band dip | 5295 | 3.75 | 60% | +0.004 | +0.001 -0.002 +0.010 | -0.028 / -0.015 | -0.020, 100% | -0.040 | rejected |
| CONT momentum continuation | 2011 | 1.43 | 34% | -0.019 | -0.110 -0.027 +0.028 | -0.109 / -0.075 | -0.022, 57% | -0.056 | rejected |
| WKRSI weekly RSI | 1960 | 1.39 | 57% | -0.023 | -0.147 -0.036 +0.049 | -0.107 / -0.073 | -0.009, 11% | -0.048 | rejected |

STOCH narrowly misses the strict pass mark, which allows for the many rules tried, so luck is not ruled out. No second round, no tuning.

## Follow-up checks of the existing rules (25 Dec 2026)
QuantConnect, failed companies included, same period:
- RSI2 with a stop that can trigger on the entry day: n 873, 0.62/wk, win 68%, +0.102R; periods +0.111 +0.107 +0.093; low +0.034 / +0.059. Holds.
- DOWN3, 81 nearby settings: 94% above 0R, 100% beat the same-day group, median +0.030R vs +0.011R, worst -0.006, best +0.053. Middle setting n 2519, +0.046R vs +0.023R. Holds, small edge.
- WEAK (unusually weak shares in a calm market): n 3488, 2.47/wk, win 47%, -0.054R; random -0.028R, beats 0%. Rejected.

Own data (survivors only, so flattering): DOWN3 grid 96% above 0R, median +0.034R vs +0.014R. Entry-day stop: RSI2 +0.118 to +0.115R, market dip +0.089R unchanged. 18 filter tags: none shown to help (closest: fear on RSI2, p 0.107). Sector cap: max 1 +0.066R, worst drop -25.6R; max 2 +0.074R, -28.4R; max 3 +0.071R, -31.9R; none +0.071R, -32.3R.

## Ten test methods on five rules, and how accurate each method is (25 Dec 2026)
Terms: research/stress/PROTOCOL.md, committed first (6c2cd4a, 9b9a9d7); full numbers in research/stress/result.txt. Own data 2005 to 11 Mar 2026, today's companies only, except M1 (QuantConnect, failed companies included). Not reviewed by Munger.
- RSI2, market dip, DOWN3 and STOCH pass all ten. GAP passes 8: it lost on shares ranked 51-200 (-0.056R) and beat 92% of shuffled markets (95% needed); only 224 trades.
- Weakest pass: DOWN3 made only +0.009R (ranks 51-200) and +0.003R (201-500), and lost 0.104R on 78 trades from 12 Mar to 18 Dec 2026.
- STOCH against a fairer random group (strong shares only): +0.119R vs +0.066R. About half of its profit comes from owning strong shares, half from the dip. The QuantConnect comparison (random -0.016R) was too easy: its random picks could be sold at once by the rule's own exit.
- New months, 12 Mar to 18 Dec 2026, shown only: STOCH +0.158R (86), GAP +0.132R (26), DIP +0.063R (60), RSI2 -0.012R (20), DOWN3 -0.104R (78). Australia, Oct 2024 to Dec 2026: GAP +0.133R (32), RSI2 +0.118R (59), STOCH +0.011R (233), DOWN3 +0.004R (209), DIP -0.110R (126).
- Accuracy on 30 fake and 30 planted-edge strategies (about +0.10R, 1,500 trades each): shuffled market 100%, luck range 97%, random traders 95%, messy trading 92%, other shares 88%, every period 77%, walk-forward 70%, price noise 65%, nearby settings 63%. QuantConnect history not measurable this way. Only 60 strategies, so give or take about 10 points.
- Lesson: noise, nearby settings and walk-forward pass most fakes (70%, 73%, 57%). One fake passed 8 of 9. Judge by shuffled market, random traders and luck range first.
- Limits: the five rules were picked because they did well on much of this same history, so passing is easier for them than for the untouched fakes. The first accuracy figure for the shuffled market (53%) was a mistake in the check and was redone.

## $10,000 account at $100 a trade (25 Dec 2026)
research/stress/ten_k.py, FTMO's shares of today (hindsight), own data 2016 to 11 Mar 2026, costs included, no compounding. Exploratory: no pass marks were fixed first, nothing adopted.
- Own exits: best three (RSI2, dip, STOCH) 2.5 a week, +0.135R, about $1,730 a year, 19% losing years (redrawn), worst drop $3,518. All seven 4.9 a week, +0.169R, about $4,340 a year, worst drop $4,836, up to 41 trades open.
- Only a stop and a 3R target: best three 1.5 a week, 41% wins, +0.383R, about $3,030 a year, worst drop $4,230. All seven 3.1 a week, +0.373R, about $6,110, worst drop $8,634, median 33 open. Random strong-market buys with the same exit made +0.241R, so most of it is a rising market and today's winners.
- FTMO step 1 at $100 a trade, closed trades only (so failures are understated): best three 69% pass, all seven 55%; with the 3R target 60% and 50%.

## Limit on open trades (25 Dec 2026)
research/stress/limits.py, terms fixed first in PROTOCOL_limits.md (f6c6ad5). RSI2, dip and STOCH in one account, own exits, one trade per share, marked daily, lows of all open trades counted at once. Today's companies only; starts overlap, so the pass rates are rough. Unfinished starts are left out.
FTMO two-step pass rate at 1% a trade, 50 most traded shares, 2005-15 / 2016-26: limit 2 100% / 100% (but about half the starts never finished), 3 88% / 79%, 4 80% / 55%, 5 71% / 57%, 6 66% / 50%, 8 58% / 50%, 10 36% / 30%, 12 30% / 21%, none 30% / 21%. Median months to pass both steps: limit 3 15 / 19, 5 9 / 7, none 3 / 3.
At 1.5% a trade: limit 2 87% / 68%, 3 64% / 39%, 5 47% / 24%, none 19% / 14%.
Every limit up to 10 beats no limit in both periods, and the order is nearly smooth, so it is not one lucky number. The cost: fewer trades (limit 3 about 0.9 a week, 5 about 1.5, none 2.8) and less profit in R a year.
These replace the earlier 69% (best three, step 1 only, closed trades only, FTMO's list of today): marked daily it is 56% for step 1 and 48% for both steps on that list, 21-30% on the fairer list.

## Sizing and ranking ideas from recent books and authors (25 Dec 2026)
research/stress/books.py, terms fixed first in PROTOCOL_books.md (6d55697). Three best rules in one account, fresh starts, both FTMO steps within 24 months, nothing left out. Passed / failed in %, 2005-15 then 2016-26; the rest ran out of time.
- 1% a trade, strongest first: limit 3 68/11 and 51/7; limit 5 64/23 and 59/34.
- None of the six ideas met the marks: CUSHION (less risk as the account falls), NEAR (half risk near the target), BOTH, STORM (half risk in a volatile market), WILD (most volatile share first), CALM (calmest first).
- CUSHION cut failures at limit 5 to 2% and 7%, but flat risk of the same average size (0.71-0.77%) did about as well and passed more: 67/3 and 64/10. Simply risking less is enough. The flat 0.75% figure was seen after the run, so it is a lead, not a pass.
- Strongest first passed more often than the average of ten random orders in all four cells (by 5 to 22 points). Keep it.
- The 79-88% for limit 3 in the section above left out starts that never finished. With a 24-month clock it is 51-68%.

## Night study (26 Dec 2026: research/stress/PROTOCOL_night.md, night.py to night7.py; 50 most traded US shares, today's companies, Feb 2005 to 11 Mar 2026)
- Filters, kept minus removed average R in 2005-15 / 2016-26: NEWS +0.206 / -0.270; QUIET -0.037 / -0.113; INDEX +0.021 / +0.029 (beats 76% of random splits); RESIDUAL +0.058 / -0.004. None held up. LOUD (seen in QUIET's result) on ranks 51-200: +0.007 / +0.013; on 201-500: -0.019 / -0.021. Failed.
- Wider stops (4, 6, 10 ATR): lower average R for all three rules in both periods, mostly higher % per trade. No use at a fixed risk.
- Exits: LOSER5 and HALF4 worse for every rule. Pullback held up to 40 days +0.138R (75% of redraws), 60 days +0.163R (85%), against +0.118R. Bar was 95%.
- Metals place (4 stocks + 1 metals trend, 0.75%): passed/failed 69/7 and 64/13 against 69/2 and 63/13. Not better. The first run had a path error and is void.
- Alert set (RSI-2, dip, breakout, gap up, smooth leaders), 5 open, 0.75%: 23/28 and 67/13 against 69/2 and 63/13 for the best three. Block method over all years: 40% (27-54) against 53% (37-68), best three ahead in 86% of redraws; bar was 90%. Not confirmed.
- Odds, block method, passed/failed % at edge 100, 75, 50, 0%: 0.5% 32/2 24/6 17/10 7/26; 0.6% 42/6 33/13 26/22 14/41; 0.75% 53/17 44/26 35/37 21/59; 1% 54/39 45/49 35/60 23/72; 1.5% 36/64 31/69 25/74 22/78.
- Picking 3 of 21 rules each January 2010-26 from past trades only: by average R +0.142R (80% range +0.079 to +0.212, 11 of 17 years above 0), by t value +0.074R (+0.035 to +0.111, 13 of 17), our three +0.104R (+0.063 to +0.144, 13 of 17), all rules +0.058R.
- Luck against skill: see lessons.md.
- Entry time (night8.py): LATE (close of entry day) change in R 2005-15 / 2016-26: dip -0.012 / -0.013, pullback -0.018 / +0.009. LIMIT 0.25 ATR under the signal close, per signal: dip +0.031 / -0.014, pullback -0.053 / -0.033; 61% filled. Neither better. The replay matched the simulator exactly.
- FTMO long fee per night, 45 US shares, knowledge/ftmo_all.csv at the last close: median 0.0214%, middle half 0.0209-0.0217%. AVGO shows a credit, not explained.
- Similar trades (night9.py M): plain 1,658 trades +0.113R, 53/17 passed/failed; ALIKE 1,640, +0.118R, 53/15, fails less in 74% of redraws; NEW2 1,626, +0.105R, 51/23, fails less in 0%. Neither better.
- Cost per side (night9.py N): 0.02% +0.128R 58/14; 0.07% +0.113R 53/17; 0.12% +0.098R 48/21; 0.20% +0.074R 39/30. Days of 5,309 at the low: 104 under -2%, 12 under -3%, none under -5%; average 3.2 open, all 5 on 36% of days. Daily lows of all trades are assumed to come together, which overstates bad days.
- Pausing (night10.py O): plain 53/17; PAUSE1 (rule's last 20 paper trades below 0) 1,285 trades +0.062R, 31/22, fails less in 14% of redraws; PAUSEALL (last 30 of all) 1,138, +0.050R, 28/29, fails less in 2%. Failed.
- Fading (night10.py P), no place limit, all three: 2005-09 +0.123R (790), 2010-14 +0.058 (972), 2015-19 +0.122 (908), 2020-24 +0.147 (822), 2025 to Mar 2026 +0.069 (259). Today's companies, and the rules were picked on these years.
- FTMO terms (night11.py Q, R; night12.py S; ftmo.com read 26 Dec 2026): the balance-based daily rule replaces our equity-based one. Old terms barely move (0.75%: 53/17, 44/26, 35/37, 21/58 at edge 100, 75, 50, 0%). New Swing terms (3%, 6%): 0.5% 27/2 19/14 13/19 7/37; 0.6% 34/22 27/31 21/40 12/60; 0.75% 28/70 18/79 15/82 9/88; 1% 11/89 11/89 6/94 5/95. All open trades' daily lows are taken together, which overstates breaches.
- Earnings ahead (night13.py T, entries 2009 on): EXIT the day before changes R by +0.010 / -0.019 (2009-15 / 2016-26), above 0 in 22% of redraws; SKIP reports in the next 5 sessions, kept minus removed +0.034 / -0.190, 13%, 192 trades skipped. Neither better. The high average of trades held into a report is partly because trades that lasted long enough had not been stopped.
- Room (night13.py U): leaving out buys over 100% of the account changes 1,658 trades to 1,652 and 53/17 to 53/16.
- HOLD60 on fresh shares (night14.py V), change in R 2005-15 / 2016-26: ranks 51-200 +0.055 / +0.089 (94% of redraws), 201-500 -0.041 / +0.003 (35%). Did not hold up. HOLD40: +0.035 / +0.003 (70%) and +0.036 / +0.044 (83%). Pullback at 20 days: top 50 +0.119R (1,818), 51-200 +0.025R (2,353), 201-500 +0.078R (2,232).
- FTMO's own shares (night15.py W), 5 places, balance rule, passed/failed at edge 100 and 75%: best three 5% daily 0.5% 13/1 9/2, 0.6% 23/3 17/7, 0.75% 36/10 29/16; 3% daily 11/10 7/12, 18/20 13/29, 21/57 17/63. RSI-2 and dip only: 5% daily 5/0 4/1, 10/1 8/3, 19/13 16/15; 3% daily 4/9 3/10, 7/18 5/27, 11/71 8/77. 1,317 and 1,085 trades.

## 70% wins with a runner (26 Dec 2026, the owner's request, whole team)
Terms research/stress/PROTOCOL_win70.md; win70.py, win70_acct.py, win70_check.py and team_*.py. 180 exit versions on five entries, chosen on 2005-15. FTMO's shares, 5 places, 2005-15 | 2016-26:
- DIP + STOCH, sell 2/3 at +0.3R, stop to entry, rest up to 60 days (DIP with a 3 ATR trail): 0.87 a week 68.5% +0.010R | 0.91, 70.7%, +0.110R. Misses one a week: not a pass.
- RSI2 own exit + those two (mix made after seeing results): 0.94, 68.4%, +0.024R | 1.02, 70.2%, +0.095R. Best three with own exits: 1.03, 51.5%, +0.034R | 1.20, 56.1%, +0.145R.
- The exit makes the 70%: random strong shares with the same exit win about 70% too. Fair random check (win70_check.py; the first one was unfair to random for STOCH): STOCH better in 99% (top 50, 2005-26), 91% (top 50, 2016-26), 89% (FTMO, 2016-26); DIP 100, 99, 97%.
- FTMO both steps at 0.75%, 5% daily, pass/fail: 24 months 6/2 for the mix, 36/10 with own exits; 10 years 86/7 and 79/21; own exits at 0.5% risk 87/8. A high win rate acts like taking less risk.
- 95% range of the 2016-26 win rate 66-75%; best 10 trades 66% of the profit; longest gap over a year (team_munger.py). Entry 0.25% worse: 67.8%, +0.083R (team_bernal.py). Adding GAP: 1.05 a week, 71.2%, but 0.92 in 2005-15 (team_connors.py).
- Crypto: all four entries lost in the check period, one with 74% wins. Metals pullback: 77%, +0.15R, 0.29 a week, beats random in 90% (bar 95%), lost before 2006 (team_kotegawa.py).
- Independent rebuild matches trade for trade; no look-ahead (team_simons.py). Survivors only.

## Outside tools against our trade checker (26 Dec 2026: `research/stress/tools_compare.py`, seeds 7 and 11 to 13)
Downloaded to `~/.cache/falcon-tools`: LuxAlgo prop-firm-sim (MIT), Trading-Model-Analysis-Suite (MIT), skill-backtest-overfit (GPL, run separately, no code copied), martex-quant (MIT, crypto only, cannot read our trades).
- Our first checker wrongly passed the best of 40 no-edge strategies 32.5% of the time: redrawing 12 months is too kind to a short history. Fixed: every trade alone and whole months together, the worse answer counts. Fresh seeds, wrong passes: grouped trades 6.0%, separate 3.3%, best of 40 1.5%. It finds a true 0.10R edge 85% of the time.
- Fresh seeds, others: overfit tool 8.2 / 4.3 / 0.0%, suite t-test 18.0 / 4.2 / 3.8%, suite sign flip 20.8 / 4.2%, suite block bootstrap 11.5 / 9.3%. The grouped case is built by month, which suits our method.
- Prop Firm Sim, FTMO Swing 2-step, market-dip trades, pass at 0.5 / 0.75 / 1 / 2%: 43 / 59 / 61 / 49, counting anything open after 365 trading days as failed. Ours within 24 months: 41 / 54 / 51 / 34. It redraws runs of about 5 trades, so it breaks up groups that lose together: too optimistic for us. Use it for fees, payouts and exact rules.
