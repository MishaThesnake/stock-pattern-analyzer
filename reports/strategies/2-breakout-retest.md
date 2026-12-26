# Breakout and retest

**Verdict: no validated edge. 0 of 4 markets passed the pass marks fixed before testing.** Not used in the scan or the alerts.

Labels: **[tested]** = measured here on our data. **[sourced]** = published by FTMO. **[assumed]** = my estimate. **[unvalidated]** = an idea, not shown to be true.

## 1. Exact definition
Trade the exit from a range that was already defined by completed bars, either on the break or when price returns to the broken edge.

## 2. Hypothesis [unvalidated]
A range may collect stop orders beyond its edges, and a broken edge may hold because trapped traders exit there. This is a hypothesis (unvalidated).

## 3. Market conditions
Range = highest high and lowest low of the last 30 or 60 completed bars. Width at most 5 or 8 ATR (30 bars) and 7 or 11 ATR (60 bars). At least two bars within 0.5 ATR of each edge.

## 4. Entry rules (written for longs)
Five entries, each tested alone: intrabar break (stop order at the edge); close beyond the edge; strong close (body over 0.8 ATR, close in the top third); retest (limit at the edge, valid 12 bars, so never-retested breaks are missed trades); retest plus a bullish candle closing back above the edge.
Each with and without the daily trend filter.

Shared by every variant:
- Market eligible only after 260 bars of history. Signals use completed bars only; a market order fills at the next bar's open.
- A trade is rejected if the stop is closer than 0.5 ATR or further than 8 ATR, or if a position from the same variant and side is already open.
- "Level" exits also need at least 1R of room to the level.
- If stop and target fall inside one bar, the stop counts. Gaps through the stop fill at the open.
- Shorts are the same rules on mirrored prices.
- ATR = 14-bar average true range. A swing high or low needs 3 lower highs (or higher lows) on each side on the daily chart, and counts only after those 3 bars have closed.

## 5. Stop
1 ATR inside the broken edge. Retest plus candle: 0.25 ATR beyond the 3-bar retest low.

## 6. Exits, each tested alone
2R, 3R, 4R; measured move (range height); 5 ATR trailing stop; swing trailing stop. Time limit 180 four-hour bars or 60 days.

Position sizing: results are in R (1R = the amount risked), so they do not depend on size. Drawdown and yearly figures assume 0.5% risk a trade purely for illustration. The owner chooses the real size.

## 7. Filters and indicators tested
480 configurations, all in `reports/manual4_all.csv`, losers included; effect of each setting in `reports/manual4_filters.csv`. 2005-2016: 20% of those with 30+ trades made money, median -0.19R; 2017-2026: 27% of those with 30+ trades made money, median -0.13R.

Not tested: volume (OANDA volume is one broker's tick count, not market volume), a session filter, next higher-timeframe level as target, partial exits.

**Immediate break, close beyond, retest, or retest with extra confirmation?** [tested, all variants pooled, after costs]

| Entry | Compared with | Difference | 90% range | Reading |
|---|---|---|---|---|
| close beyond | intrabar break | +0.21R | +0.17 to +0.25 | better |
| strong close | close beyond | +0.03R | +0.00 to +0.07 | better |
| retest | close beyond | +0.05R | +0.02 to +0.08 | better |
| retest + candle | retest | -0.06R | -0.10 to -0.01 | worse |

## 8. Period
OANDA hourly prices, January 2005 (gold April 2006) to 11 December 2026, built into 4-hour, daily (17:00 New York close) and weekly bars. Choice made on 2005-2016, judged on 2017-2026.

## 9-16. Results of the one pick per market, 2017-2026, after costs [tested]
|  | EURUSD | GBPUSD | USDJPY | XAUUSD |
|---|---|---|---|---|
| Variant | 4H, strong close, 30 bars, wide range, daily trend, exit: level | 4H, close beyond, 30 bars, wide range, daily trend, exit: level | 4H, retest + candle, 60 bars, tight range, no filter, exit: 2R | 4H, strong close, 30 bars, tight range, no filter, exit: 2R |
| 9. Trades | 57 | 85 | 47 | 63 |
| 10. Win rate (90% range) | 35% (26-46%) | 29% (22-38%) | 36% (26-48%) | 40% (30-50%) |
| 11. Average win / loss | +2.44R / -1.08R | +3.09R / -1.07R | +1.80R / -1.07R | +1.91R / -1.08R |
| 12. Expectancy | **+0.15R** | **+0.16R** | **-0.03R** | **+0.11R** |
| 90% range | -0.20 to +0.51 | -0.20 to +0.54 | -0.36 to +0.31 | -0.19 to +0.42 |
| 13. Profit factor | 1.22 | 1.21 | 0.95 | 1.17 |
| 14. Max drawdown at 0.5% risk | -4.7% | -7.4% | -4.4% | -2.6% |
| Return a year at 0.5% risk | +0.4% | +0.6% | -0.1% | +0.4% |
| 15. Before costs / double costs | +0.25R / +0.05R | +0.23R / +0.08R | +0.05R / -0.12R | +0.22R / -0.00R |
| Random entries, same stop and exit | -0.08R | -0.06R | -0.09R | -0.10R |
| 16. 2017-2021 / 2022-2026 | -0.19R / +0.49R | +0.11R / +0.19R | -0.10R / +0.04R | +0.10R / +0.11R |
| On 2005-2016, when chosen | +0.28R | +0.24R | +0.34R | +0.17R |
| Average holding | 5.7 days | 3.9 days | 7.2 days | 4.6 days |
| Share of time in a trade | 9% | 9% | 9% | 8% |
| Longest losing run | 6 | 14 | 5 | 4 |
| Passed | no | no | no | no |

**Walk-forward** (every two years from 2013, choose again using only earlier data):

|  | EURUSD | GBPUSD | USDJPY | XAUUSD | All four |
|---|---|---|---|---|---|
| Trades | 130 | 108 | 132 | 83 | 453 |
| Win rate | 22% | 24% | 30% | 30% | 26% |
| Expectancy | -0.03R | +0.07R | -0.11R | -0.01R | **-0.03R** |
| 90% range | -0.37 to +0.35 | -0.26 to +0.44 | -0.34 to +0.13 | -0.32 to +0.32 | -0.18 to +0.15 |

**The same picks on eight markets never used to choose them** (AUDUSD, USDCAD, USDCHF, NZDUSD, EURJPY, GBPJPY, EURGBP, XAGUSD; 2005-2026):

| Pick from | Trades | Win rate | Expectancy | 90% range | Markets up |
|---|---|---|---|---|---|
| EURUSD | 812 | 29% | -0.05R | -0.16 to +0.06 | 2 of 8 |
| GBPUSD | 1204 | 26% | -0.04R | -0.13 to +0.06 | 3 of 8 |
| USDJPY | 1198 | 32% | -0.14R | -0.21 to -0.06 | 1 of 8 |
| XAUUSD | 1545 | 35% | -0.05R | -0.11 to +0.01 | 1 of 8 |

**Total R by year** (blank = no trade; 2005-2016 is the period used to choose):

| Year | EURUSD | GBPUSD | USDJPY | XAUUSD |
|---|---|---|---|---|
| 2005 | -0.1 | -0.1 | +1.7 |  |
| 2006 | +1.8 | +8.6 | +11.8 | +2.8 |
| 2007 | +2.4 | +1.9 | +5.5 | +3.2 |
| 2008 | +1.4 | +2.6 | +0.9 | +1.8 |
| 2009 | +1.6 | -3.0 | +3.9 | -1.4 |
| 2010 | -0.6 | +3.5 | -5.3 | +1.4 |
| 2011 | +6.1 | +3.8 | +2.2 | +0.4 |
| 2012 | -1.0 | -3.2 | +0.1 | -5.6 |
| 2013 | -0.6 | -0.5 | +1.8 | +1.7 |
| 2014 | +2.8 | +4.5 | -1.5 | +5.8 |
| 2015 | +3.8 | +1.1 | +1.7 | +2.4 |
| 2016 | -1.1 | +0.5 | +1.7 | -2.4 |
| 2017 | -2.0 | -4.4 | -6.6 | -0.3 |
| 2018 | -0.7 | +3.1 | -2.1 | -1.9 |
| 2019 | -0.7 | -0.8 | +2.2 | +0.9 |
| 2020 | -2.7 | +0.1 | +1.5 | +0.6 |
| 2021 | +0.7 | +3.6 | +2.7 | +4.8 |
| 2022 | +0.5 | +14.1 | -1.3 | -0.4 |
| 2023 | +1.8 | -2.9 | +1.7 | +0.9 |
| 2024 | +0.5 | +3.8 | +2.6 | -1.2 |
| 2025 | +4.7 | +8.8 | +0.6 | +0.6 |
| 2026 | +6.6 | -12.1 | -2.8 | +2.8 |

## 17. Known weaknesses
- The picks shrink or reverse on new data, the usual sign of a lucky choice among many variants.
- Spreads are assumed (gold 0.03%, EURUSD 0.010%, GBPUSD and USDJPY 0.012%) [assumed]. Commission $5 a lot and swaps are FTMO's own for today [sourced], applied to all past years; real past swaps differed. I read the $5 as covering both sides.
- OANDA prices, not FTMO's. Extra slippage in fast markets and news is not modelled, and there is no news filter.
- 35 to 120 trades a pick is a small sample: a small edge could exist and not be detectable.
- All variants share the same few markets, so their results are not independent.

## 18. Best markets and regimes [tested, all variants pooled, after costs]
| Regime at entry | 2005-2016 | 2017-2026 |
|---|---|---|
| against 200-day trend | -0.36R | -0.30R |
| high volatility | -0.13R | -0.15R |
| long | -0.21R | -0.08R |
| low volatility | -0.23R | -0.16R |
| range (ADX<20) | -0.16R | -0.11R |
| short | -0.19R | -0.24R |
| trend (ADX>25) | -0.24R | -0.20R |
| with 200-day trend | -0.07R | -0.04R |

Gold longs against random gold longs with the same stops and exits:

| Chart | Period | Strategy | Random buys |
|---|---|---|---|
| 4H | 2006-2016 | -0.19R | -0.12R |
| 4H | 2017-2026 | +0.24R | +0.11R |
| D | 2006-2016 | +0.03R | +0.22R |
| D | 2017-2026 | +0.26R | +0.44R |

These pooled tables were read after the fact. They describe where losses were smaller and are not trading rules.
