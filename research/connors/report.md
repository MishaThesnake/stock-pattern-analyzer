# Stock desk (Connors): market-dip leaders. Verdict: NOT A PASS, "promising, unproven"

Hold-out FTMO stocks: +0.069R a trade, but the 90% range is -0.001 to +0.139, so pass mark 2 is missed. On the wider US list it fails (+0.025R, negative at double costs).

## Final rule (long only, `rule.py`)
1. Market line = average daily return of all US stocks on file (about 500), compounded. Trigger: its 2-day RSI closes below 20. Only the first trigger for each calendar week of entry counts.
2. Rank FTMO stocks with 252+ days of history by .4 x 63-day + .2 x (126 + 189 + 252-day) return.
3. Buy the 6 strongest not already held at the next open (6 new trades a week at most).
4. Stop 2.5 x ATR(20). No target. Sell at the open after 5 full trading days.

## Search (2011-2018 only)
60 configurations, all in `configs.csv` (F_ = FTMO stocks, W_ = about 450 other US stocks in ten fixed groups of 45).
- About zero or negative on the wider list: weekly reversal, momentum, 52-week highs, pullbacks in strong stocks, big falls without a gap, squeezes, volume shocks, gap drift. Shorts lost the most.
- Only buying after the whole market fell helped. Random stocks bought on the same days earned much of it.
- Neighbours (RSI 15/25, hold 7, 3 a day) stayed positive on both lists. Hold 3 and stops 2/3 ATR were tested with a 200-day filter, also positive.
- The filter was dropped: same result, one setting fewer, and it left 2008 with about 18 trades on a Nasdaq 100 count.
- Warning seen before the hold-out: with US500 as the trigger (usable only from 2014) the result was +0.012R and -0.003R.

## Results
| | Trades a week | Win | Avg R | 90% range | 2x costs | Halves | Random days / same days |
|---|---|---|---|---|---|---|---|
| Build, FTMO | 2.86 | 57.5% | +0.095 | +0.038 to +0.156 | +0.049 | +0.105 / +0.086 | -0.011 / +0.038 |
| Build, wider | 2.86 a group | 55.3% | +0.054 | +0.009 to +0.099 | +0.006 | +0.095 / +0.011 | -0.007 / +0.040 |
| **Hold-out, FTMO** | 2.89 | 53.6% | +0.069 | **-0.001 to +0.139** | +0.034 | +0.024 / +0.107 | +0.006 / +0.021 |
| **Hold-out, wider** | 2.89 a group | 52.9% | +0.025 | **-0.032 to +0.085** | **-0.016** | -0.003 / +0.048 | -0.009 / -0.002 |
| Hold-out, top 6 of all 450 | 2.89 | 55.1% | +0.089 | +0.014 to +0.171 | +0.063 | +0.032 / +0.137 | not run |

Hold-out marks: 1 pass (lowest year 120), **2 fail**, 3 pass, 4 pass, 5 pass (beat all 100 random runs of each kind).

## Weaknesses
- Trades come in blocks of six: 1,200 trades are only 200 entry days. About half of all weeks have no trade.
- Worst entry day -6.7R; worst drop in closed R -37.2R against +83.1R in total.
- 2024 gave +49R of the +83R. 2022 lost 23R; 2025 and 2026 were slightly negative. Without the best 5 entry days: +0.035R.
- The FTMO list is today's winners (NVDA, AMD, MSTR, AVGO, TSLA, PLTR traded most). The wider list is also today's survivors.

## Checks
Second implementation on the build period: 1,194 of 1,194 trades identical. 25 truncation dates: no earlier trade or score changed. Entries equal the next open.

## Not verified
Real FTMO spreads and quotes; dividends (ignored); delisted stocks; a US500 trigger after 2018. AVGO's long swap is listed as income, so the median swap was charged. Trades open at the end are marked at the last close.
