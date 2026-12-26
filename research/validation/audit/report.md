# Adversarial review of the validation run (2026-12-21)
Reviewer: independent of the builder. All numbers come from the scripts in this folder (list at the end). R = average result per trade in units of risk, after costs. "p" = share of redrawn months, or of random twins, that is at least as bad for the strategy.

## Short answer
- The code is clean. No look-ahead found, and separate code gives the same trades.
- The marks are softer than they look. A strategy with no edge passes everything except the random twin 5% to 12% of the time.
- The random twin was unfair for the trend rules: it bought on any day, also in falling markets. With a fair twin both metal strategies lose their mark m8.
- After correcting for the 45 pairs tested, nothing is proven (best Holm p = 0.17).
- 3 of 8 stay as paper tests: A1, T1, T4. T2, T3, T5 and A2 metal are downgraded. B1 metal is rejected.
- Nothing was wrongly rejected.
- M1 is not shown to be an improvement. M4 on B1 metal is only a watch-list idea.

## Verdicts
| Strategy | Tested R | Verdict | Strongest reason for | Strongest reason against |
|---|---|---|---|---|
| A1 RSI-2 dip, stocks | +0.081 | CONFIRMED FOR PAPER TEST | Beats all six kinds of random twin (p 0.000), +0.079R on the other price source | Depends on limit fills: +0.041R if price must go 0.1 ATR below the limit, -0.005R at 0.2 ATR |
| T1 market dip | +0.089 | CONFIRMED FOR PAPER TEST | Works on shares it was not built on: +0.082R on ranks 51-200 (p 0.012) | Only 195 different entry weeks. Random leaders bought on the same days made +0.070R |
| T4 smooth leaders | +0.128 | CONFIRMED FOR PAPER TEST (weak) | Beats random leaders on the same days (p 0.003), +0.107R on the other source | No better than the Nasdaq 100 on the same days (p 0.28). Rolling walk-forward only +0.029R |
| T2 breakout | +0.172 | DOWNGRADE | Beats random leaders (p 0.003) | Mostly the Nasdaq and a few giants: +0.036R over the index (p 0.27), +0.039R without the 10% biggest later winners |
| T3 gap up | +0.315 | DOWNGRADE | Beats random buys on the same days (p 0.010) | Loses on ranks 51-200 (-0.056R, 561 trades). Ten trades make 92% of the profit |
| T5 growth after earnings | +0.174 | DOWNGRADE | +0.143R over the Nasdaq on the same days (p 0.005) | Growth adds nothing provable: any 2% rise after a report makes +0.100R (p 0.12). Loses on ranks 51-200 (-0.044R) |
| A2 Minervini, metals | +0.488 | DOWNGRADE | Positive on OANDA prices too (+0.375R) | Random buys in the same uptrend make +0.37R (p 0.27; +0.32R, p 0.13 in a second version). Without the ten best trades -0.009R |
| B1 pullback, metals | +0.124 | REJECT as written | Positive on OANDA prices (+0.149R) | Fails a fair twin (p 0.11 to 0.29) and narrowly misses mark m1. The rule as written in the inventory gives +0.061R; +0.124R needs small print that is only in the code |

DOWNGRADE = watch only. Do not count it as a found edge and give it no weight in an account.

## 1. Look-ahead and leakage: attack failed
Price files were cut at 31 Mar 2010, 30 Jun 2015 and 15 Sep 2021, and everything was rebuilt from the cut files (universe, ranks, market line, ATR, stops, earnings). All signals of A1, A2 and B1 metal and T1-T5 before the cut were identical: 0 differences (`out_trunc.csv`).
- The "price above 5" rule uses prices adjusted later, which is a leak. It works against the strategies. Without it: A1 +0.079, T1 +0.096, T2 +0.202, T3 +0.373, T4 +0.129, T5 +0.192.
- T5: 121 of 225 trades used growth numbers filed after the entry. Those made +0.171R, the others +0.178R, so no visible gain from it.

## 2. Second rebuild: attack failed, with one exception
I had already read the builder's code, so this is separate code, not a fully blind test.
| | Mine | Builder | Same trades |
|---|---|---|---|
| A1 stock | 601, +0.081 | 601, +0.081 | 601 |
| A2 metal | 125, +0.488 | 125, +0.488 | 125 |
| B1 metal, with the code's small print | 304, +0.125 | 304, +0.124 | 302 |
| B1 metal, inventory text only | 418, +0.061 | 304, +0.124 | 240 same entries, 73 same results |
| T3 | 224, +0.315 | 224, +0.315 | 224 |
| T4 | 866, +0.128 | 866, +0.128 | 866 |

## 3. Survivorship: serious, size unknown
The protocol says "few dead companies". The truth is none: all 4,530 tickers still trade in 2026. Lehman, Bear Stearns, Merrill, Countrywide, Fannie Mae, Yahoo, EMC, Twitter and 11 more I looked for are missing.
| | As tested | Without names that later fell 75%+ | Only those names | Without the 10% biggest later winners |
|---|---|---|---|---|
| A1 | +0.081 | +0.086 | +0.068 | +0.074 |
| T1 | +0.089 | +0.060 | +0.041 | +0.060 |
| T2 | +0.172 | +0.140 | +0.159 | +0.039 |
| T3 | +0.315 | +0.439 | +0.251 | +0.149 |
| T4 | +0.128 | +0.057 | +0.237 | +0.086 |
| T5 | +0.174 | +0.183 | +0.160 | +0.131 |

In fairness: the rules stayed positive on names that later collapsed, so failed companies would not clearly have ruined them. Full losses needed to erase the profit, per 100 trades: A1 8, T1 8, T4 12, T2 16, T5 17, T3 30. I cannot give a true bound without a file that contains dead companies.

## 4. Periods and concentration
| | 2005-09 | 2010-14 | 2015-19 | 2020-26 | From 2021 (90% low) | Top 5 / top 10 trades, share of profit |
|---|---|---|---|---|---|---|
| A1 | +0.056 | +0.171 | -0.028 | +0.103 | +0.110 (+0.026) | 23% / 39% |
| T1 | +0.147 | -0.026 | +0.117 | +0.126 | +0.128 (-0.008) | 16% / 27% |
| T2 | +0.022 | +0.111 | +0.333 | +0.227 | +0.099 (-0.115) | 41% / 68% |
| T3 | +0.214 | +0.405 | +0.229 | +0.363 | +0.445 (+0.007) | 56% / 92% |
| T4 | +0.140 | +0.043 | +0.187 | +0.152 | +0.125 (-0.050) | 22% / 39% |
| T5 | none | +0.128 | +0.194 | +0.184 | +0.176 (-0.007) | 42% / 74% |
| A2 metal | +0.788 | +0.587 | -0.211 | +0.467 | +0.735 (-0.049) | 65% / 102% |
| B1 metal | +0.052 | +0.128 | +0.072 | +0.212 | +0.230 (+0.027) | 27% / 52% |

No single year or 5-year block turns any of the eight negative when left out. Worst case: A2 metal +0.280 without 2025.
12 Mar to 18 Dec 2026, other source: A1 -0.166R (26 trades), T1 +0.058 (66), T2 +0.178 (63), T3 +0.132 (26), T4 +0.076 (43), T5 +0.105 (22). Too few to judge. A1 had not been shown on these months before.

## 5. Costs
| | Spread can grow (times) | Financing can grow (times) | R with stops filled 0.25 ATR worse | R with double spread, double financing, 0.1 ATR stop slip |
|---|---|---|---|---|
| A1 | 4.9 | 5.6 | +0.065 | +0.036 |
| T1 | 5.1 | 4.9 | +0.076 | +0.039 |
| T2 | 9.2 | 2.0 | +0.156 | -0.023 |
| T3 | 20.7 | 3.2 | +0.274 | +0.137 |
| T4 | 6.7 | 2.6 | +0.104 | +0.014 |
| T5 | 11.4 | 4.2 | +0.164 | +0.099 |
| A2 metal | 41.9 | 2.4 | +0.419 | +0.112 |
| B1 metal | 14.5 | 2.2 | +0.080 | -0.005 |

The B1 stop-slip columns assume a stop of 2 ATR, because its real stop varies. A2 metal's financing is slightly overstated (part exits ignored).

A1 limit orders: +0.071R if the price must go 0.01 or 0.02 ATR below the limit, +0.049 at 0.05, +0.041 at 0.1, -0.005 at 0.2. Bought at the next open without a limit: +0.046R (1,218 trades, p 0.032). Choosing the orders before knowing which fill changes nothing (+0.083R). Plan on about +0.05 to +0.07R, not +0.08R.

FTMO's swap on platinum is about 0.033% a night on today's price; the test used 0.026%. Gold (0.023%) and stocks fit.

## 6. Is the random twin fair? No for trend rules
| | Real | Builder's twin (any day) | Fair twin | p with fair twin |
|---|---|---|---|---|
| A1 | +0.081 | -0.010 | same trend filter, no RSI: -0.019 | 0.000 |
| T1 | +0.089 | -0.018 | same days, leaders: +0.070 | 0.033 |
| T2 | +0.172 | -0.006 | up-market days, leaders: +0.107 | 0.003 |
| T3 | +0.315 | +0.027 | same days, leaders: +0.178 | 0.080 |
| T4 | +0.128 | +0.004 | same days, leaders: +0.057 | 0.003 |
| T5 | +0.174 | -0.002 | any 2% rise after a report: +0.100 | 0.117 |
| A2 metal | +0.488 | +0.079 | same trend filter: +0.368 | 0.273 |
| B1 metal | +0.124 | +0.008 | same trend filter: +0.053 | 0.113 |

Leaders = strength rank 0.7+, price above the 50-day, 50-day above the 200-day.

**Other statistics.** Confidence range, PBO and CPCV are coded correctly (checked on made-up data with and without an edge; my own PBO agrees).
- Deflated Sharpe (m6) is broken as a mark. Its spread mixes all 2,770 settings, including rules that lose with a yearly Sharpe of -10. The bar becomes a yearly Sharpe of 2.63; the best of the 2,770 has 0.62. So "PROVEN IN HISTORY" could never happen. With a fair bar (luck only) the eight still fail: 1% to 22%, best T4.
- m3 only asks for "above 0". The rolling walk-forward is not clearly above zero for A1 (p 0.18), T1 (0.17), T3 (0.13), T4 (0.30), T5 (0.20). It is for T2, A2 metal and B1 metal (0.02 to 0.03).
- m4 and m7 are easy: with no edge at all they pass 29% to 45% and 19% to 40% of the time, because the 16 to 27 settings are near-copies. m3, m7 and the 80% range together: 5% to 12%.
- Trades overlap: T1's 1,260 trades fall in 195 weeks. Its real error is 0.038R, not 0.021R.

## 7. Which markets
- FTMO shares carry the stock results: T1 +0.136 against +0.052 for the rest, T2 +0.283 / +0.078, T3 +0.564 / +0.102, T4 +0.189 / +0.065, A1 +0.106 / +0.060, T5 +0.198 / +0.146. FTMO's list is today's winners, so this is hindsight.
- Ranks 51-200 by volume: T1 +0.082, A1 +0.039, T4 +0.044, T2 +0.040, T5 -0.044, T3 -0.056.
- Metals: A2 gold +0.586, platinum +0.632, silver +0.225. On OANDA prices with FTMO's swap, A2 platinum is only +0.107 (34 trades). B1 profit is 64% gold.
- Palladium, never used for these two rules: A2 +0.633R (33 trades) and B1 +0.156R (118) at the builder's costs. At a wider spread (assumed 0.10% a side) and FTMO's swap: +0.399 (p 0.10) and +0.064 (p 0.25). This is mild support, not proof.
- The same A2 rule loses on indices (-0.35R) and B1 loses on indices, crypto and stocks. "Metals" is the best of four classes.

## 8. Market exposure or skill?
| | Over the Nasdaq 100, same days and money | p | Yearly gain left after market exposure, 1% risk a trade | p |
|---|---|---|---|---|
| A1 | +0.080R | 0.002 | +1.8% | 0.046 |
| T1 | +0.047R | 0.016 | +4.3% | 0.022 |
| T2 | +0.036R | 0.265 | +3.9% | 0.163 |
| T3 | +0.224R | 0.026 | +2.4% | 0.070 |
| T4 | +0.024R | 0.278 | +3.8% | 0.027 |
| T5 | +0.143R | 0.005 | +1.8% | 0.032 |
| A2 metal (against 3 metals) | not run | | +2.2% | 0.157 |
| B1 metal (against 3 metals) | not run | | +1.5% | 0.058 |

First columns: before costs on both sides; A1 is a little flattered, because its limit entry comes after the open. Last columns: the index pays the same financing. Held as a CFD the Nasdaq had a Sharpe of about 0.35, the stock candidates 0.37 to 0.63. Held without financing (a normal share account) the Nasdaq had about 0.7, better than all six (T5's own years: 0.91 against 0.63).

## 9. The process
- T1-T5 were picked from 17 families on 2005-2016 and checked on the years after. This run scores them on those same years, so the marks are not new evidence.
- 45 strategy-class pairs were judged. Chance of an average at or below zero: T4 0.004, T2 0.006, T1 0.008, T5 0.011, T3 0.014, A1 0.015. After correction for 45 tests the best is 0.17 (Holm); the false discovery rate is about 11%.
- Of 25 plain A and B pairs with enough trades, 3 passed. Without any edge 1 to 3 would pass everything except the twin.
- 271 changes were tried and 27 marked better (10%). A market filter switched on and off at random is marked better 6% to 17% of the time. Only 6 of the 27 are also above zero in both halves.
- **M1.** The gain is not better than a random filter: A1 p 0.16, T5 p 0.08, A2 crypto p 0.36. The same test on the same years was already in `reports/market_trend.csv` before the protocol was committed, so it is not a new confirmation. A2 crypto stays negative after mid-2022 (-0.056R).
- **M4 on B1 metal.** Better than expected: +0.287R, all six neighbours +0.18 to +0.26, +0.300 on OANDA prices, beats random buys in the same uptrend (p 0.020). But it is one of 271 tries, and palladium gives +0.122 (p 0.21). Watch only.
- A paper test cannot prove these. If the tested averages were true, an 80% chance of a clear result needs 268 trades (T5) to 1,402 (T1): 19 to 49 years at their own pace. Twelve weeks give 1 to 14 trades each. It can only catch bad fills and broken rules.

## Wrongly rejected? No
| | Why the rejection stands |
|---|---|
| A2 stock | Random buys while the market is above its 200-day do as well (p 0.44). +0.006R since 2021 |
| A3 index | Beats random buys (p 0.003 or less), but only 50 different entry weeks, 90% range from -0.12, five trades make 50% of the profit. Closest miss |
| A2 crypto | -0.019R without 2021. Walk-forward negative |
| T6 gold pullback | Five trades make 97% of the profit. Twin 6%, average +0.007R without them |

## Bugs and faults, most serious first
| # | Where | Fault | Effect |
|---|---|---|---|
| 1 | `run_ab.py` line 23, `twins()`; `round2/lib.py` line 88, `random()` | Twin buys on any day, not only when the trend or market filter is on | A2 metal m8 goes from p 0.000 to 0.13-0.27, B1 metal from 0.025 to 0.11-0.29. By the protocol's own rule both are no longer PAPER TEST |
| 2 | `PROTOCOL.md`, data table | "Few dead companies": there are none | All stock results flattered by an unknown amount |
| 3 | `judge.py` line 57 with `lab/stats.py` line 23 | Deflated Sharpe uses the spread of all unrelated settings | m6 is 0% for every strategy; "PROVEN" is impossible |
| 4 | `judge.py` line 64 | m3 has no significance test; m4 and m7 nearly free | No-edge rules pass all but the twin 5% to 12% of the time |
| 5 | `INVENTORY.md`, B1 | Small print missing (green candle, 1 ATR limit under the average, 0.1 ATR under the dip, 0.5 ATR to the old high, first day only, 30-day limit) | +0.061R from the text, +0.124R from the code |
| 6 | `run_rest.py` line 81 | Team versions judged on the years they were chosen on | Marks for T1-T5 are not independent |
| 7 | `round2/lib.py`, `fill()` | Two price sources mixed: one includes dividends (Coca-Cola in June 2010 is 62% of the other source), one does not. Apple and 21 others are missing before 2010 | 5% of member days use the second source. "Dividends ignored" in the round 2 protocol is wrong. Effect on R not measured |
| 8 | `round2/lib.py`, `panel()` | "Price above 5" on adjusted prices leaks later splits | Works against the strategies (section 1) |

## What I would change
1. Use the fair twins above for m8, and report p-values for the walk-forward.
2. A1: log every limit order, filled or not, and compare with the test.
3. Run T4 or T2, not both: their monthly results correlate 0.74.
4. Get a price file with dead companies before any claim about stocks.

## Not done
No file with dead companies was available, so section 3 is a stress test, not a bound. Hansen SPA and the Monte Carlo code were read, not rebuilt. T1, T2 and T5 were not rebuilt by me. Historic swap rates were not used.

## Files
`a1_trades.py` years, concentration, costs, markets. `a2_twins.py` twins. `a3_trunc.py` cut files. `a4_blind.py` rebuild. `a5_stats.py` statistics, luck, many tests. `a6_robust.py` survivors, other shares, fills, metals. `a7_changes.py` M1 and market exposure. `a8_misc.py` T5 filing dates, price sources, power. `a9_palladium.py`. Outputs: matching `.txt` and `out_*.csv`.
