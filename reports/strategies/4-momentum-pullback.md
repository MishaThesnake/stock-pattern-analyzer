# Momentum pullbacks

**Verdict: no validated edge. 0 of 4 markets passed the pass marks fixed before testing.** Not used in the scan or the alerts.

Labels: **[tested]** = measured here on our data. **[sourced]** = published by FTMO. **[assumed]** = my estimate. **[unvalidated]** = an idea, not shown to be true.

## 1. Exact definition
After an unusually strong move, wait for a controlled correction and enter when the move resumes.

## 2. Hypothesis [unvalidated]
Strong moves may continue because information spreads gradually. This is a hypothesis (unvalidated).

## 3. Market conditions
Impulse = a new 20-bar high that is either 4 ATR above the 10-bar low, or made with ADX over 25 and positive direction. It stays valid for 15 bars.

## 4. Entry rules (written for longs)
1. Impulse as above. 2. At least 2 bars later the pullback has retraced 15-38%, 38-62% or 15-62% of the impulse (each tested alone). 3. Price is not more than 0.25 ATR above the old high, which avoids chasing.
4. Trigger, each tested alone: close above a minor swing high; limit at that broken high; a completed bullish candle closing above the previous high; break of a 4-bar consolidation under 2 ATR tall.
Baseline: buy the impulse bar itself.

Shared by every variant:
- Market eligible only after 260 bars of history. Signals use completed bars only; a market order fills at the next bar's open.
- A trade is rejected if the stop is closer than 0.5 ATR or further than 8 ATR, or if a position from the same variant and side is already open.
- "Level" exits also need at least 1R of room to the level.
- If stop and target fall inside one bar, the stop counts. Gaps through the stop fill at the open.
- Shorts are the same rules on mirrored prices.
- ATR = 14-bar average true range. A swing high or low needs 3 lower highs (or higher lows) on each side on the daily chart, and counts only after those 3 bars have closed.

## 5. Stop
0.25 ATR beyond the pullback low. Baseline: 2 ATR.

## 6. Exits, each tested alone
2R, 3R, 4R; impulse length projected from the pullback low; 5 ATR trailing stop; swing trailing stop. Time limit 180 four-hour bars or 60 days.

Position sizing: results are in R (1R = the amount risked), so they do not depend on size. Drawdown and yearly figures assume 0.5% risk a trade purely for illustration. The owner chooses the real size.

## 7. Filters and indicators tested
308 configurations, all in `reports/manual4_all.csv`, losers included; effect of each setting in `reports/manual4_filters.csv`. 2005-2016: 21% of those with 30+ trades made money, median -0.12R; 2017-2026: 39% of those with 30+ trades made money, median -0.05R.

Not tested: MACD, RSI and rate of change as impulse definitions, higher-timeframe levels as targets, partial exits.

**Does waiting for the pullback beat entering the impulse?** [tested, all variants pooled, after costs]

| Entry | Compared with | Difference | 90% range | Reading |
|---|---|---|---|---|
| structure break | impulse entry | -0.05R | -0.12 to +0.01 | no clear difference |
| retest of break | impulse entry | -0.06R | -0.14 to +0.01 | no clear difference |
| directional candle | impulse entry | -0.06R | -0.10 to -0.02 | worse |
| small consolidation break | impulse entry | -0.05R | -0.11 to +0.01 | no clear difference |

## 8. Period
OANDA hourly prices, January 2005 (gold April 2006) to 11 December 2026, built into 4-hour, daily (17:00 New York close) and weekly bars. Choice made on 2005-2016, judged on 2017-2026.

## 9-16. Results of the one pick per market, 2017-2026, after costs [tested]
|  | EURUSD | GBPUSD | USDJPY | XAUUSD |
|---|---|---|---|---|
| Variant | 4H, structure break, ADX over 25, medium 38-62%, exit: ATR trail | 4H, retest of break, ADX over 25, medium 38-62%, exit: 2R | 4H, small consolidation break, 4 ATR impulse, shallow 15-38%, exit: ATR trail | 4H, structure break, ADX over 25, medium 38-62%, exit: swing trail |
| 9. Trades | 60 | 63 | 55 | 58 |
| 10. Win rate (90% range) | 27% (18-37%) | 33% (24-44%) | 22% (14-32%) | 31% (22-42%) |
| 11. Average win / loss | +2.58R / -0.96R | +1.85R / -1.06R | +2.43R / -0.99R | +1.74R / -0.70R |
| 12. Expectancy | **-0.01R** | **-0.09R** | **-0.25R** | **+0.06R** |
| 90% range | -0.37 to +0.39 | -0.36 to +0.19 | -0.57 to +0.11 | -0.28 to +0.45 |
| 13. Profit factor | 0.98 | 0.88 | 0.68 | 1.12 |
| 14. Max drawdown at 0.5% risk | -7.9% | -7.1% | -9.7% | -5.2% |
| Return a year at 0.5% risk | -0.1% | -0.3% | -0.7% | +0.2% |
| 15. Before costs / double costs | +0.07R / -0.10R | -0.03R / -0.15R | -0.17R / -0.32R | +0.18R / -0.06R |
| Random entries, same stop and exit | -0.19R | -0.03R | -0.12R | -0.03R |
| 16. 2017-2021 / 2022-2026 | -0.10R / +0.10R | -0.22R / +0.02R | -0.61R / +0.16R | +0.24R / -0.09R |
| On 2005-2016, when chosen | +0.32R | +0.07R | +0.38R | +0.31R |
| Average holding | 8.7 days | 4.6 days | 6.9 days | 5.1 days |
| Share of time in a trade | 14% | 8% | 10% | 8% |
| Longest losing run | 14 | 7 | 12 | 8 |
| Passed | no | no | no | no |

**Walk-forward** (every two years from 2013, choose again using only earlier data):

|  | EURUSD | GBPUSD | USDJPY | XAUUSD | All four |
|---|---|---|---|---|---|
| Trades | 84 | 157 | 78 | 81 | 400 |
| Win rate | 25% | 31% | 27% | 31% | 29% |
| Expectancy | +0.05R | +0.02R | -0.06R | +0.18R | **+0.04R** |
| 90% range | -0.32 to +0.48 | -0.17 to +0.25 | -0.41 to +0.36 | -0.17 to +0.55 | -0.12 to +0.20 |

**The same picks on eight markets never used to choose them** (AUDUSD, USDCAD, USDCHF, NZDUSD, EURJPY, GBPJPY, EURGBP, XAGUSD; 2005-2026):

| Pick from | Trades | Win rate | Expectancy | 90% range | Markets up |
|---|---|---|---|---|---|
| EURUSD | 1130 | 25% | -0.14R | -0.23 to -0.02 | 3 of 8 |
| GBPUSD | 1123 | 34% | -0.07R | -0.14 to -0.00 | 2 of 8 |
| USDJPY | 1030 | 23% | -0.09R | -0.20 to +0.03 | 3 of 8 |
| XAUUSD | 1222 | 31% | -0.07R | -0.14 to +0.02 | 2 of 8 |

**Total R by year** (blank = no trade; 2005-2016 is the period used to choose):

| Year | EURUSD | GBPUSD | USDJPY | XAUUSD |
|---|---|---|---|---|
| 2005 | +1.9 | +1.6 | +3.2 |  |
| 2006 | +3.1 | -1.2 | +3.9 | +2.9 |
| 2007 | +0.9 | -3.3 | +3.9 | +0.1 |
| 2008 | +6.5 | +0.8 | +1.7 | -0.7 |
| 2009 | -4.2 | +0.9 | -3.9 | +4.5 |
| 2010 | +9.2 | -1.1 | -5.1 | +1.3 |
| 2011 | -0.0 | -2.8 | -5.0 | -1.9 |
| 2012 | +2.6 | +1.6 | +18.3 | +2.4 |
| 2013 | +4.2 | +7.5 | -5.5 | +11.7 |
| 2014 | +3.0 | -1.5 | +4.6 | -0.7 |
| 2015 | +0.7 | +2.8 | +0.5 | -1.1 |
| 2016 | -7.6 | -0.3 | +10.8 | +5.7 |
| 2017 | +0.5 | -2.2 | -3.8 | +3.4 |
| 2018 | +2.0 | -1.1 | -7.3 | +4.1 |
| 2019 | -5.3 | +1.9 | -2.8 | -0.7 |
| 2020 | -5.3 | -5.3 | -3.2 | -2.9 |
| 2021 | +4.7 | +0.6 | -0.5 | +2.3 |
| 2022 | -2.1 | -5.4 | +7.2 | -2.3 |
| 2023 | +2.1 | +0.7 | +0.4 | -1.1 |
| 2024 | -2.6 | -2.4 | -0.8 | +0.7 |
| 2025 | -2.0 | +4.5 | +0.5 | +5.4 |
| 2026 | +7.2 | +3.1 | -3.1 | -5.6 |

## 17. Known weaknesses
- The picks shrink or reverse on new data, the usual sign of a lucky choice among many variants.
- Spreads are assumed (gold 0.03%, EURUSD 0.010%, GBPUSD and USDJPY 0.012%) [assumed]. Commission $5 a lot and swaps are FTMO's own for today [sourced], applied to all past years; real past swaps differed. I read the $5 as covering both sides.
- OANDA prices, not FTMO's. Extra slippage in fast markets and news is not modelled, and there is no news filter.
- 35 to 120 trades a pick is a small sample: a small edge could exist and not be detectable.
- All variants share the same few markets, so their results are not independent.

## 18. Best markets and regimes [tested, all variants pooled, after costs]
| Regime at entry | 2005-2016 | 2017-2026 |
|---|---|---|
| against 200-day trend | -0.23R | -0.10R |
| high volatility | -0.13R | -0.13R |
| long | -0.16R | +0.04R |
| low volatility | -0.10R | -0.01R |
| range (ADX<20) | -0.05R | -0.05R |
| short | -0.08R | -0.17R |
| trend (ADX>25) | -0.11R | -0.08R |
| with 200-day trend | -0.05R | -0.03R |

Gold longs against random gold longs with the same stops and exits:

| Chart | Period | Strategy | Random buys |
|---|---|---|---|
| 4H | 2006-2016 | -0.04R | -0.06R |
| 4H | 2017-2026 | +0.24R | +0.15R |
| D | 2006-2016 | -0.18R | +0.11R |
| D | 2017-2026 | +0.28R | +0.41R |

These pooled tables were read after the fact. They describe where losses were smaller and are not trading rules.
