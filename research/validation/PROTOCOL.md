# Validation protocol (2026-12-21), committed before any result of this run
**Limit that cannot be fixed:** most of these years were already used for other tests here. No untouched history is left. This run can reject a strategy, or allow a paper test. Only new live signals can prove one.

## Data and costs
| Class | Prices | Span | Traded universe |
|---|---|---|---|
| US stocks (A, B) | `us_all` | 2005 - 11 Mar 2026 | the 50 most traded AT THAT DATE. Few dead companies in the file, so results are flattered |
| US stocks (A4-A6, E) | same | same | all liquid shares, as their rules need |
| Metals, indices | Stooq world file | 2005 - 18 Dec 2026 | 3 metals; 12 indices as they start |
| Crypto | Binance, delisted coins included | 2018 - 19 Dec 2026 | the 30 most traded coins at that date |
| Forex, gold (C, D) | OANDA hourly | 2005 - 11 Dec 2026 | gold, EURUSD, GBPUSD, USDJPY |
| Bitcoin (A7) | Binance 5-minute | 2017 - 2026 | one market |
Spread, commission and slippage per side, and financing per night: stocks 0.07% / 0.022%; crypto 0.115% / 0.082%; metals 0.016% / 0.026%; indices 0.02% / 0.026%; forex from `manual4.costs`. Spreads are assumed. Stop before target in the same bar; gaps fill at the open; a limit fills only if the low goes BELOW it.

## Account used for the performance numbers
1% risk per trade (illustration, not advice), at most 8 open per strategy and class (champions: 10, 5 new a day; forex: one per market, side), strongest first. Marked to market every day.

## Tests
1. Original rule, then its grid (27 neighbours for A and B: 3 values each of the signal, the stop and the exit).
2. Walk-forward: choose the setting on the past 4 years (rolling) or all the past (anchored), trade the next year.
3. CPCV: 10 groups, 2 test groups, 45 splits, 9 paths, purge and embargo of the 95th percentile holding time plus one week.
4. PBO: 16 blocks. 5. Deflated Sharpe, counting every setting in this run. 6. Hansen SPA.
7. Monte Carlo: 10,000 runs, months of daily results redrawn in blocks (keeps overlap between trades); losing runs from blocks of 10 trades.
8. Regimes by the class's own market line on the entry day: 100-day move above +0.5 / below -0.5 of its usual size = bull / bear, else sideways; 20-day volatility above or below its 2-year median; entries within 1 day of a US central bank decision or jobs report.
9. Random twin: same count, market, side, stop and exits, random days. 200 runs for A and B. For C, D, E the earlier random tests are used.
10. Second engine for A1-A3 and B: the older `falcon/engine.py`, same trades wanted.

## Marks
| | Mark |
|---|---|
| m1 | Average R above 0 with the 90% range (months redrawn) above 0 |
| m2 | Above 0 at double spread and commission |
| m3 | Rolling and anchored walk-forward both above 0 |
| m4 | At least 8 of 9 CPCV paths above 0 |
| m5 | PBO under 20% |
| m6 | Deflated Sharpe 95%+ |
| m7 | At least 75% of the grid above 0 |
| m8 | Better than 95% of random twins |
| m9 | Above 0 without its 5 best trades |
| m10 | Not below 0 in more than one of bull, bear, sideways, high and low volatility (30+ trades each) |
PROVEN IN HISTORY = all ten. PAPER TEST = m2, m3, m7, m8, m9 and an 80% range above 0. Everything else = REJECTED, with the marks it failed. Under 100 trades = too few to judge.
The owner's targets are reported beside them: profit factor 1.5, out-of-sample Sharpe 1, worst drop under 15%, 2-4 trades a week.

## Modified versions (after the originals, one change at a time, A and B strategies)
M1 market above its 200-day average. M2 calm market only. M3 stop to entry after +2R. M4 a third off at 2R, 4R, 6R, stop to entry after the first. M5 out after 10 days. M6 enter one day later. M7 stop 1.5x wider. M8 trail 3 ATR under the highest close instead of the normal exit. M9 the same rule upside down (shorts).
A change counts as better only if it improves BOTH 2005-2015 and 2016 on (crypto: before and after mid-2022) and 90%+ of months-redrawn comparisons. All are listed, good or bad.
The team's own versions (F1, F3, F4, F8, G2, gold) go through the same marks, listed separately.

## Corrections after the independent review (2026-12-21, written after the results; the text above is unchanged)
1. The data table says "few dead companies". There are none: all 4,530 shares in the file still trade in March 2026. Every stock result is flattered by an unknown amount.
2. m8 compared with random buys on any day. It now also needs to beat random buys made only while the rule's own trend conditions hold (`fair_twin.py`); the worse of the two counts.
3. m6 used the spread across all unrelated settings, so nobody could pass. The report shows the luck-only version beside it. All candidates still fail.
4. m3, m4 and m7 are easy marks: a rule with no edge passes everything but m8 5-12% of the time.
5. The reviewer's verdict (`audit/report.md`) is final: the builder cannot overrule it.
