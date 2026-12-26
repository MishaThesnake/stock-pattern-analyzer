# Tudor-Jones desk: macro book (2026-12-20)
**Nothing passed.** The final rule lost 0.029R per trade on the hold-out and failed all five pass marks.

## Final rule
Daily bars (17:00 New York close), 64 markets, same settings everywhere.
- Long: close above its 200-day average, below its 5-day average, and down more than 2.5 ATR(20) in 5 days. Short: mirror image.
- Enter next open. Fixed stop 5 ATR. Exit at the open after a close back beyond the 5-day average, or after 10 bars.
- Skip if expected cost is over 0.2R. At most 2 open trades sharing a currency (or group) in one direction, 4 new trades a week, most stretched first.

## Build period, 2006-2018: 60 configurations (`configs.csv`)
| Family | Tried | Average R after costs |
|---|---|---|
| Breakouts 20 to 200 days, stops 2 to 5 ATR, trailing or channel exit | 30 | -0.117 to -0.009 |
| Several momentum lengths agree | 5 | -0.137 to -0.073 |
| Strongest against weakest currency | 4 | -0.168 to -0.093 |
| Short-term reversal (RSI-2, 5-day move, outside close) | 19 | -0.039 to +0.002 |
| Dip entry with trend exit | 2 | -0.103, -0.093 |

Only 1 of 60 was above zero (+0.002R, 1.96 trades a week). The pick was the best with at least 2.0 trades a week and 60 a year, a rule fixed before the last 12 were run. It made -0.003R (1,403 trades, 90% range -0.022 to +0.016, random -0.016R).
No evidence of an edge existed before the hold-out; it was run because the protocol asks for one final run.

## Hold-out, 2019-01-01 to 2026-12-11 (run once)
| Pass mark | Result | |
|---|---|---|
| 2 to 4 trades a week, 60+ every year | 1.96 a week, lowest year 83 | FAIL |
| Average R and 90% range above 0 | -0.029R, range -0.055 to -0.005 | FAIL |
| Above 0 at double costs | -0.050R | FAIL |
| Both halves above 0 | -0.034R, -0.025R | FAIL |
| Beats random entries | random -0.014R (only 2.5% of 200 random runs did worse) | FAIL |

811 trades, 59.6% wins, -0.008R before costs, 5.6 days held, at most 9 open at once.
- By group: index +0.017 (157), energy -0.001 (68), crops -0.020 (60), precious -0.024 (69), forex -0.025 (306), exotics -0.103 (139), copper -0.114 (12).
- By year: 2019 -0.091, 2020 -0.058, 2021 +0.029, 2022 -0.010, 2023 -0.035, 2024 -0.085, 2025 +0.027, 2026 +0.001.
- Longs -0.016R, shorts -0.047R. Do not promote "index only": it was seen after the fact.

## Checks
- `check_rule.py`: an independent bar-by-bar replay matches every build trade, and cutting the data at three dates leaves earlier trades unchanged. `check.py` does the same for the trend and currency rules, but not the channel exit.
- `qc.py`: no unexplained bad bars after 2005. Weekend bars dropped. Long gaps: AUS200 2011 and 2012, palladium and platinum, USDCNH 2014.

## Limits
- Today's swap is applied to all history, as the protocol requires. Old rates differed, so past swap costs, and which trades the cost filter skips, are only approximate.
- Spreads are assumed. OANDA prices are not FTMO's. Oil, gas and crop contract rolls are not checked.
- No data: soybeans, cocoa, coffee, cotton, heating oil, DXY, USDSGD, USDHKD, USDILS. Left out as duplicates: gold and silver in EUR and AUD.
- SPN35 starts in December 2016, USDCNH in 2011, N25 in 2008. Hourly data and pre-2005 Stooq data were not used.
- Market map: `M` in `lib.py`.
