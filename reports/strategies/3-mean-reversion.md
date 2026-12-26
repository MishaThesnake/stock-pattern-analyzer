# Mean reversion

**Verdict: no validated edge. 0 of 4 markets passed the pass marks fixed before testing.** Not used in the scan or the alerts.

Labels: **[tested]** = measured here on our data. **[sourced]** = published by FTMO. **[assumed]** = my estimate. **[unvalidated]** = an idea, not shown to be true.

## 1. Exact definition
Trade back toward the 20-bar average after price has stretched a measured distance from it. One entry only: no averaging down.

## 2. Hypothesis [unvalidated]
Short bursts may overshoot when liquidity is thin and then correct. This is a hypothesis (unvalidated).

## 3. Market conditions
Tested with no regime filter, with ADX under 20, and with a flat average (moved under 0.5 ATR in 10 bars).

## 4. Entry rules (written for longs)
Stretch, each tested alone: below the Bollinger band (20, 2); z-score under -2.5; RSI(14) under 30; over 2.5 ATR from the average.
Trigger, each tested alone: at the stretch; after closing back inside; rejection candle; close above a minor swing high within 10 bars of the stretch.

Shared by every variant:
- Market eligible only after 260 bars of history. Signals use completed bars only; a market order fills at the next bar's open.
- A trade is rejected if the stop is closer than 0.5 ATR or further than 8 ATR, or if a position from the same variant and side is already open.
- "Level" exits also need at least 1R of room to the level.
- If stop and target fall inside one bar, the stop counts. Gaps through the stop fill at the open.
- Shorts are the same rules on mirrored prices.
- ATR = 14-bar average true range. A swing high or low needs 3 lower highs (or higher lows) on each side on the daily chart, and counts only after those 3 bars have closed.

## 5. Stop
1 ATR under the signal bar (at the stretch) or 0.5 ATR under the 10-bar low (other triggers). Never the average itself.

## 6. Exits, each tested alone
Back at the average (next open after the close reaches it); 1R; 2R; half at the average and half at 2R. Time limit 180 four-hour bars or 60 days.

Position sizing: results are in R (1R = the amount risked), so they do not depend on size. Drawdown and yearly figures assume 0.5% risk a trade purely for illustration. The owner chooses the real size.

## 7. Filters and indicators tested
376 configurations, all in `reports/manual4_all.csv`, losers included; effect of each setting in `reports/manual4_filters.csv`. 2005-2016: 20% of those with 30+ trades made money, median -0.10R; 2017-2026: 20% of those with 30+ trades made money, median -0.09R.

Not tested: VWAP (no real volume), range middle and opposite boundary as targets, EMA as the mean, RSI and band settings other than the standard ones.

**Can a temporary stretch be told apart from a real regime change?** [tested, all variants pooled, after costs]

| Entry | Compared with | Difference | 90% range | Reading |
|---|---|---|---|---|
| back inside | at extension | +0.01R | -0.01 to +0.03 | no clear difference |
| rejection candle | at extension | -0.01R | -0.04 to +0.02 | no clear difference |
| structure break | at extension | +0.06R | -0.01 to +0.13 | no clear difference |

## 8. Period
OANDA hourly prices, January 2005 (gold April 2006) to 11 December 2026, built into 4-hour, daily (17:00 New York close) and weekly bars. Choice made on 2005-2016, judged on 2017-2026.

## 9-16. Results of the one pick per market, 2017-2026, after costs [tested]
|  | EURUSD | GBPUSD | USDJPY | XAUUSD |
|---|---|---|---|---|
| Variant | 4H, at extension, 2.5 ATR from mean, ADX under 20, exit: half mean + 2R | D, back inside, 2.5 ATR from mean, any regime, exit: 1R | D, at extension, Bollinger 2 SD, ADX under 20, exit: 2R | 4H, structure break, RSI under 30, any regime, exit: 2R |
| 9. Trades | 116 | 71 | 51 | 37 |
| 10. Win rate (90% range) | 36% (29-44%) | 58% (48-67%) | 24% (15-34%) | 27% (17-40%) |
| 11. Average win / loss | +1.73R / -1.01R | +0.96R / -1.05R | +1.94R / -1.14R | +1.71R / -1.05R |
| 12. Expectancy | **-0.02R** | **+0.11R** | **-0.41R** | **-0.30R** |
| 90% range | -0.22 to +0.18 | -0.08 to +0.29 | -0.72 to -0.10 | -0.62 to +0.00 |
| 13. Profit factor | 0.97 | 1.26 | 0.53 | 0.60 |
| 14. Max drawdown at 0.5% risk | -6.2% | -2.2% | -12.8% | -7.4% |
| Return a year at 0.5% risk | -0.1% | +0.4% | -1.1% | -0.6% |
| 15. Before costs / double costs | +0.07R / -0.10R | +0.15R / +0.07R | -0.29R / -0.53R | -0.20R / -0.40R |
| Random entries, same stop and exit | -0.08R | -0.04R | -0.12R | -0.09R |
| 16. 2017-2021 / 2022-2026 | +0.16R / -0.14R | +0.27R / -0.02R | -0.66R / -0.13R | -0.25R / -0.35R |
| On 2005-2016, when chosen | +0.09R | +0.18R | +0.23R | +0.30R |
| Average holding | 1.8 days | 9.4 days | 9.8 days | 8.4 days |
| Share of time in a trade | 6% | 18% | 14% | 9% |
| Longest losing run | 8 | 4 | 7 | 12 |
| Passed | no | no | no | no |

**Walk-forward** (every two years from 2013, choose again using only earlier data):

|  | EURUSD | GBPUSD | USDJPY | XAUUSD | All four |
|---|---|---|---|---|---|
| Trades | 101 | 108 | 83 | 97 | 389 |
| Win rate | 43% | 53% | 34% | 44% | 44% |
| Expectancy | -0.05R | +0.00R | -0.28R | -0.02R | **-0.08R** |
| 90% range | -0.25 to +0.14 | -0.15 to +0.16 | -0.47 to -0.06 | -0.22 to +0.18 | -0.18 to +0.02 |

**The same picks on eight markets never used to choose them** (AUDUSD, USDCAD, USDCHF, NZDUSD, EURJPY, GBPJPY, EURGBP, XAGUSD; 2005-2026):

| Pick from | Trades | Win rate | Expectancy | 90% range | Markets up |
|---|---|---|---|---|---|
| EURUSD | 1832 | 33% | -0.17R | -0.22 to -0.12 | 1 of 8 |
| GBPUSD | 1304 | 51% | -0.03R | -0.09 to +0.02 | 2 of 8 |
| USDJPY | 997 | 32% | -0.12R | -0.20 to -0.05 | 0 of 8 |
| XAUUSD | 683 | 34% | -0.09R | -0.18 to +0.01 | 3 of 8 |

**Total R by year** (blank = no trade; 2005-2016 is the period used to choose):

| Year | EURUSD | GBPUSD | USDJPY | XAUUSD |
|---|---|---|---|---|
| 2005 | +6.7 |  |  |  |
| 2006 | -3.1 | +1.8 | +1.5 | +4.8 |
| 2007 | +8.0 | +3.7 | -3.7 | +5.0 |
| 2008 | -3.9 | -4.1 | +4.3 | +0.8 |
| 2009 | -4.3 | -1.2 | +6.8 | +1.4 |
| 2010 | +6.6 | +0.8 | +1.7 | +7.4 |
| 2011 | +4.9 | +4.8 | +7.5 | -6.3 |
| 2012 | -2.9 | +3.7 | +0.2 | +4.8 |
| 2013 | -4.5 | -1.4 | -4.4 | -1.7 |
| 2014 | +4.1 | +0.3 | +5.8 | -3.3 |
| 2015 | +4.0 | +2.6 | -3.4 | +3.5 |
| 2016 | -3.2 | +3.8 | -0.3 | +2.6 |
| 2017 | -3.8 | +0.6 | -5.5 | -0.2 |
| 2018 | +5.2 | +1.7 | -2.4 | +1.7 |
| 2019 | -4.8 | +1.6 | -4.8 | +1.6 |
| 2020 | +2.6 | +3.8 | -2.2 | -2.4 |
| 2021 | +8.7 | +0.7 | -3.1 | -5.3 |
| 2022 | -7.3 | -0.2 | -1.4 | -4.8 |
| 2023 | +7.2 | -1.3 | -2.5 | -2.4 |
| 2024 | -1.7 | +0.6 | -3.3 | +3.7 |
| 2025 | -2.0 | +0.6 | -0.3 | -3.1 |
| 2026 | -5.8 | -0.3 | +4.4 | -0.0 |

## 17. Known weaknesses
- The picks shrink or reverse on new data, the usual sign of a lucky choice among many variants.
- Spreads are assumed (gold 0.03%, EURUSD 0.010%, GBPUSD and USDJPY 0.012%) [assumed]. Commission $5 a lot and swaps are FTMO's own for today [sourced], applied to all past years; real past swaps differed. I read the $5 as covering both sides.
- OANDA prices, not FTMO's. Extra slippage in fast markets and news is not modelled, and there is no news filter.
- 35 to 120 trades a pick is a small sample: a small edge could exist and not be detectable.
- All variants share the same few markets, so their results are not independent.

## 18. Best markets and regimes [tested, all variants pooled, after costs]
| Regime at entry | 2005-2016 | 2017-2026 |
|---|---|---|
| against 200-day trend | -0.14R | -0.11R |
| high volatility | -0.11R | -0.05R |
| long | -0.10R | -0.07R |
| low volatility | -0.10R | -0.12R |
| range (ADX<20) | -0.15R | -0.11R |
| short | -0.10R | -0.11R |
| trend (ADX>25) | -0.07R | -0.09R |
| with 200-day trend | -0.04R | -0.07R |

Gold longs against random gold longs with the same stops and exits:

| Chart | Period | Strategy | Random buys |
|---|---|---|---|
| 4H | 2006-2016 | -0.13R | -0.08R |
| 4H | 2017-2026 | -0.06R | -0.01R |
| D | 2006-2016 | -0.07R | -0.01R |
| D | 2017-2026 | +0.05R | +0.09R |

These pooled tables were read after the fact. They describe where losses were smaller and are not trading rules.
