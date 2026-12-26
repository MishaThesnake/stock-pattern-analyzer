# Trend-following pullbacks

**Verdict: no validated edge. 0 of 4 markets passed the pass marks fixed before testing.** Not used in the scan or the alerts.

Labels: **[tested]** = measured here on our data. **[sourced]** = published by FTMO. **[assumed]** = my estimate. **[unvalidated]** = an idea, not shown to be true.

## 1. Exact definition
Enter in the direction of an established daily trend after price has retraced at least one daily ATR and then shows a reversal.

## 2. Hypothesis [unvalidated]
Trends may persist because large orders and opinions adjust slowly, and a retracement offers a nearer stop than chasing. This is a hypothesis (unvalidated), not something these tests confirmed.

## 3. Market conditions
Daily higher high and higher low (both confirmed) with the close above the last swing low; optionally the weekly close above its 20-week EMA. Skipped when that structure is missing or broken.

## 4. Entry rules (written for longs)
1. Daily uptrend as above. 2. The 10-bar 4H low is at least 1 daily ATR under the 60-bar high.
3. Pullback area, each tested alone: any; 20 EMA; 50 EMA; broken swing high (old resistance as support); 38-62% Fibonacci of the last daily leg; demand zone (base of a daily candle with a body over 1.5 ATR).
4. Trigger, each tested alone: A) rejection or engulfing candle; B) 4H close above the last minor swing high; C) limit order at that broken swing high, valid 12 bars.
Baseline: buy the 4H close above the last daily swing high, no pullback.

Shared by every variant:
- Market eligible only after 260 bars of history. Signals use completed bars only; a market order fills at the next bar's open.
- A trade is rejected if the stop is closer than 0.5 ATR or further than 8 ATR, or if a position from the same variant and side is already open.
- "Level" exits also need at least 1R of room to the level.
- If stop and target fall inside one bar, the stop counts. Gaps through the stop fill at the open.
- Shorts are the same rules on mirrored prices.
- ATR = 14-bar average true range. A swing high or low needs 3 lower highs (or higher lows) on each side on the daily chart, and counts only after those 3 bars have closed.

## 5. Stop
0.25 ATR beyond the lowest low of the last 10 four-hour bars. Baseline: 2 daily ATR.

## 6. Exits, each tested alone
2R, 3R, 4R; last daily swing high; 5 ATR trailing stop; swing trailing stop; half at 2R with the rest trailed. Time limit 180 bars (about 30 trading days).

Position sizing: results are in R (1R = the amount risked), so they do not depend on size. Drawdown and yearly figures assume 0.5% risk a trade purely for illustration. The owner chooses the real size.

## 7. Filters and indicators tested
258 configurations, all in `reports/manual4_all.csv`, losers included; effect of each setting in `reports/manual4_filters.csv`. 2005-2016: 26% of those with 30+ trades made money, median -0.11R; 2017-2026: 27% of those with 30+ trades made money, median -0.10R.

Not tested: momentum confirmations (RSI, MACD), a news filter (no event calendar with history), a separate overextension limit, 1-hour entries.

**Does entering a retracement beat entering the breakout?** [tested, all variants pooled, after costs]

| Entry | Compared with | Difference | 90% range | Reading |
|---|---|---|---|---|
| rejection candle | breakout | -0.10R | -0.18 to -0.01 | worse |
| structure break | breakout | -0.09R | -0.16 to -0.02 | worse |
| retest of break | breakout | -0.13R | -0.21 to -0.05 | worse |

## 8. Period
OANDA hourly prices, January 2005 (gold April 2006) to 11 December 2026, built into 4-hour, daily (17:00 New York close) and weekly bars. Choice made on 2005-2016, judged on 2017-2026.

## 9-16. Results of the one pick per market, 2017-2026, after costs [tested]
|  | EURUSD | GBPUSD | USDJPY | XAUUSD |
|---|---|---|---|---|
| Variant | 4H, broken swing high, rejection candle, daily trend, exit: level | 4H, none, BASELINE breakout, daily trend, exit: swing trail | 4H, broken swing high, structure break, daily trend, exit: 3R | 4H, 20 EMA, rejection candle, daily + weekly trend, exit: level |
| 9. Trades | 59 | 99 | 52 | 78 |
| 10. Win rate (90% range) | 22% (14-32%) | 35% (28-44%) | 25% (17-36%) | 15% (10-23%) |
| 11. Average win / loss | +3.12R / -1.12R | +0.78R / -0.39R | +2.56R / -1.07R | +4.32R / -1.12R |
| 12. Expectancy | **-0.19R** | **+0.02R** | **-0.16R** | **-0.28R** |
| 90% range | -0.58 to +0.25 | -0.10 to +0.16 | -0.51 to +0.21 | -0.63 to +0.13 |
| 13. Profit factor | 0.79 | 1.09 | 0.80 | 0.70 |
| 14. Max drawdown at 0.5% risk | -10.3% | -3.1% | -8.9% | -12.3% |
| Return a year at 0.5% risk | -0.6% | +0.1% | -0.5% | -1.2% |
| 15. Before costs / double costs | -0.07R / -0.31R | +0.05R / -0.00R | -0.09R / -0.24R | -0.13R / -0.43R |
| Random entries, same stop and exit | -0.15R | -0.04R | -0.11R | -0.04R |
| 16. 2017-2021 / 2022-2026 | +0.06R / -0.50R | +0.05R / -0.01R | -0.37R / +0.08R | -0.51R / -0.05R |
| On 2005-2016, when chosen | +0.81R | +0.10R | +0.21R | +0.13R |
| Average holding | 2.3 days | 5.5 days | 11.8 days | 3.6 days |
| Share of time in a trade | 4% | 15% | 17% | 8% |
| Longest losing run | 10 | 11 | 8 | 18 |
| Passed | no | no | no | no |

**Walk-forward** (every two years from 2013, choose again using only earlier data):

|  | EURUSD | GBPUSD | USDJPY | XAUUSD | All four |
|---|---|---|---|---|---|
| Trades | 79 | 115 | 94 | 94 | 382 |
| Win rate | 19% | 33% | 28% | 16% | 25% |
| Expectancy | -0.21R | -0.03R | -0.09R | -0.46R | **-0.19R** |
| 90% range | -0.55 to +0.16 | -0.17 to +0.14 | -0.40 to +0.25 | -0.67 to -0.24 | -0.31 to -0.06 |

**The same picks on eight markets never used to choose them** (AUDUSD, USDCAD, USDCHF, NZDUSD, EURJPY, GBPJPY, EURGBP, XAGUSD; 2005-2026):

| Pick from | Trades | Win rate | Expectancy | 90% range | Markets up |
|---|---|---|---|---|---|
| EURUSD | 937 | 23% | -0.16R | -0.26 to -0.05 | 2 of 8 |
| GBPUSD | 1583 | 34% | -0.04R | -0.06 to -0.00 | 2 of 8 |
| USDJPY | 926 | 25% | -0.18R | -0.28 to -0.10 | 2 of 8 |
| XAUUSD | 1479 | 20% | -0.20R | -0.30 to -0.11 | 0 of 8 |

**Total R by year** (blank = no trade; 2005-2016 is the period used to choose):

| Year | EURUSD | GBPUSD | USDJPY | XAUUSD |
|---|---|---|---|---|
| 2005 | +0.6 | -0.1 | +6.7 |  |
| 2006 | -2.7 | +1.2 | -3.6 | -3.2 |
| 2007 | -2.1 | +1.3 | +4.7 | -3.4 |
| 2008 | +1.3 | -0.1 | +11.5 | +2.9 |
| 2009 | +3.5 | -1.9 | +2.6 | +2.4 |
| 2010 | +1.4 | +0.9 | -4.2 | -6.6 |
| 2011 | +21.8 | +0.3 | -2.5 | +3.9 |
| 2012 | -1.0 | +0.1 | -0.6 | -3.2 |
| 2013 | +14.5 | +2.0 | -3.0 | +26.0 |
| 2014 | +5.0 | +1.2 | +0.2 | -1.9 |
| 2015 | +5.8 | +1.3 | -1.7 | -2.9 |
| 2016 | +1.4 | +4.2 | +2.4 | -4.3 |
| 2017 | +7.7 | -2.9 | -6.5 | -8.0 |
| 2018 | -3.3 | +3.2 | +0.3 | -1.7 |
| 2019 | -0.9 | +1.4 | -0.2 | +0.1 |
| 2020 | -3.2 | +1.1 | -3.4 | -2.2 |
| 2021 | +1.6 | -0.5 | -0.6 | -8.1 |
| 2022 | -4.2 | +5.8 | -8.1 | +2.6 |
| 2023 | +1.2 | -0.7 | +4.9 | +3.3 |
| 2024 | -5.7 | -3.3 | +0.1 | -8.9 |
| 2025 | +1.9 | +0.4 | +6.6 | +4.6 |
| 2026 | -6.2 | -2.3 | -1.5 | -3.6 |

## 17. Known weaknesses
- The picks shrink or reverse on new data, the usual sign of a lucky choice among many variants.
- Spreads are assumed (gold 0.03%, EURUSD 0.010%, GBPUSD and USDJPY 0.012%) [assumed]. Commission $5 a lot and swaps are FTMO's own for today [sourced], applied to all past years; real past swaps differed. I read the $5 as covering both sides.
- OANDA prices, not FTMO's. Extra slippage in fast markets and news is not modelled, and there is no news filter.
- 35 to 120 trades a pick is a small sample: a small edge could exist and not be detectable.
- All variants share the same few markets, so their results are not independent.

## 18. Best markets and regimes [tested, all variants pooled, after costs]
| Regime at entry | 2005-2016 | 2017-2026 |
|---|---|---|
| against 200-day trend | -0.12R | -0.11R |
| high volatility | +0.01R | -0.10R |
| long | -0.07R | -0.01R |
| low volatility | -0.20R | -0.09R |
| range (ADX<20) | -0.07R | -0.00R |
| short | -0.14R | -0.19R |
| trend (ADX>25) | -0.09R | -0.11R |
| with 200-day trend | -0.09R | -0.09R |

Gold longs against random gold longs with the same stops and exits:

| Chart | Period | Strategy | Random buys |
|---|---|---|---|
| 4H | 2006-2016 | -0.07R | -0.09R |
| 4H | 2017-2026 | +0.04R | +0.17R |

These pooled tables were read after the fact. They describe where losses were smaller and are not trading rules.
