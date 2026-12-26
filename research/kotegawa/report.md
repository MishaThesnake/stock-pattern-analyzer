# Kotegawa desk, crypto: NOTHING PASSED (2026-12-20)
No crypto rule here gives 2 to 4 profitable trades a week. The final rule had the trade count but made nothing on the hold-out.

## Final rule (`rule.py`)
- Universe: 30 coins with the highest 20-day average dollar volume at the signal close, delisted included.
- Long when the close crosses above the 20-day average + 2 sd and Bitcoin is above its 100-day average. Short is the mirror image, with Bitcoin below it.
- Rank by 30-day return against Bitcoin (strongest for longs, weakest for shorts). At most 3 new trades a day, 5 a calendar week, one per coin.
- Next-open entry, stop 2.5 ATR(20), exit at the open after a close back across the 20-day average, or after 60 days.

## Results after costs
| | Build 2018-01 to 2022-06 | Hold-out 2022-07 to 2026-12-18 |
|---|---|---|
| Trades / a week | 623 / 2.66 | 672 / 2.88 |
| Win % | 42.9 | 32.3 |
| Average R (90% range) | +0.512 (+0.27 to +0.79) | -0.002 (-0.155 to +0.172) |
| Double costs | +0.417 | -0.094 |
| First / second half | +0.284 / +0.654 | +0.014 / -0.017 |
| Random entries, any day / same regime and trend side | +0.070 / +0.245 | +0.001 / +0.001 |
| Without best five | +0.346 | -0.099 |
| Most open at once | 23 | 19 |
| Longs / shorts | +0.654 / +0.211 | +0.076 / -0.126 |

Hold-out by year (trades, average R): 2022 half 50, -0.21; 2023 161, +0.18; 2024 169, +0.01; 2025 153, -0.21; 2026 139, +0.07.

## Pass marks
1. Frequency: 2.88 a week is inside the band. 2022 has 50 trades, under 60, but only half that year is in the hold-out.
2. Range above zero: FAIL. 3. Double costs: FAIL. 4. Both halves: FAIL. 5. Beats random: FAIL.

## Secondary numbers from the same run
- The rule run on FTMO's own list (hindsight, today's survivors): +0.159R, range -0.126 to +0.462, +0.048R at double costs. Not a pass.
- Looser data loader (keeps short-lived and relaunched coins): -0.015R.

## What to take from it
- 46 configurations were tried on the build period (`configs.csv`). All had a positive average, yet the edge did not carry over. Stable neighbours did not protect against a change of period: 2020 and 2021 made most of the build profit.
- The known Bollinger result (+0.28 to +0.34R) includes those years. This test is not that exact rule, but it is a reason to doubt it.
- Total closed R fell by up to 57R from its peak. Trades bunch: more than 8 were open on 24% of days.

## Checks
- Cutting the build data at five dates left all earlier entries and closed trades unchanged.
- Separate plain code reproduced every build trade and every hold-out trade (`checks.py`, `verify_trades.py`).
- `frozen.sha256` was written just before the hold-out run.

## Not verified
- Spread (0.10%) is assumed. Binance spot prices stand in for FTMO quotes. Whether FTMO offers each coin at each past date is unknown, and most of the traded coins are not on its list.
- 12 trades still open on 2026-12-18 are valued at that close.
- The build average came after seeing 46 variants, so it is flattering. The desk also knew earlier project results that included hold-out years.
