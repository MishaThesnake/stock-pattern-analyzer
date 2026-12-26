# Master report: the 4H/1H strategy and the champions' methods (2026-12-20)
All numbers are measured here unless marked [published]. R = the amount risked on a trade. Results are after costs unless stated. Rules and pass marks were fixed first: `PROTOCOL.md`. Independent audit: `../audit/report.md`.

**Bottom line: nothing passed.** The 4H/1H strategy has no edge. Six of seven champion methods lost money as fixed rules. Martin Luk's pullback was the only one above zero, but three trades made all of its profit and FTMO hardly lists the stocks it needs.

## 1. The 4H trend + 1H pullback strategy
The report did not give exact rules, so these are mine. Another version could behave differently. 48 versions, gold, EURUSD, GBPUSD and USDJPY, 2005-2026.

| # | Testing method | Result | What it guards against | Its weakness | Trust |
|---|---|---|---|---|---|
| 1 | Event-driven replay, full history | 7,202 trades, 35.7% wins, **-0.07R** (range -0.10 to -0.04); +0.005R before costs | Unrealistic fills | One price feed | High |
| 2 | Array-based rebuild from the text | Same trades bar 12 of 3,638 (2016-26) | Coding slips | Same data | High |
| 3 | Backtrader / backtesting.py | +0.005R / +0.003R before costs, against +0.003R | Hidden engine assumptions | Same data and signals | High |
| 4 | VectorBT | +0.022R before costs, 2,953 trades | Same | Has no time limit, so it is not the same rule. With the limit removed from ours: 2,962 trades, +0.020R, 99% of shared results equal | Medium |
| 5 | Auditor's blind rebuild | 7,202 of 7,202 entries the same | My reading of my own rules | Same data | High |
| 6 | Second price feed (HistData) | -0.07R | Bad data | Ends March 2025; needed a clock fix | High |
| 7 | One-minute replay of fills | Within 0.002R on every market | Stop or target first? | Same feed as 6 | High |
| 8 | Real bid/ask gold ticks | Median spread 0.016-0.026%, assumed 0.03% | Wrong cost guess | Dukascopy, not FTMO; five months | Medium |
| 9 | Double costs / worse stop fills | -0.14R / -0.09 to -0.14R | Optimistic costs | Assumed sizes | High |
| 10 | Rolling / anchored walk-forward | -0.02R / -0.03R | Choosing with hindsight | Depends on the window | High |
| 11 | Combinatorial purged cross-validation | 0 of 9 paths up | One lucky split | Short gaps between blocks | Medium |
| 12 | Probability of overfitting | 2% | Lucky parameters | Says only that the ranking is stable. It "passes" although all 48 versions lose | Low here |
| 13 | Deflated Sharpe, 160 tries | 0% (needs 95%) | Many attempts | Strict; misses small real edges | High |
| 14 | White / Hansen tests | p = 0.97 / 1.00 | Best-of-many luck | Same | High |
| 15 | Shuffled markets, 200 sets | Does no better than no-edge markets (p = 0.61) | Mistaking drift for skill | Destroys multi-day patterns only | High |
| 16 | Parameter grid | 0 of 48 up | Fragile settings | Only the settings I chose | High |
| 17 | Regimes | Calm -0.04R, high volatility -0.07R, choppy -0.06R, trending -0.08R | Average hiding a good regime | Many slices | Medium |
| 18 | Crisis periods | Between -0.23R (Brexit) and +0.05R (2022) | Crash risk | 39 to 296 trades each | Low |
| 19 | Price noise | -0.07R | Exact-price luck | Random noise only | Medium |
| 20 | Monte Carlo at 0.5% risk | Loses in 100% of runs | Lucky order of trades | Assumes the past repeats | Medium |

**Your eight questions, for this strategy**
1. Positive out of sample? **No**, -0.02 to -0.03R in walk-forward.
2. Profitable after costs? **No.** Costs are about 0.07R a trade and the raw edge is about zero.
3. Survives independent implementations? The *result* does: every engine finds no edge.
4. Depends on certain years? It loses in all four periods (4 of 22 years up).
5. Robust to parameters? Robustly negative: 0 of 48.
6. Overfit? There is nothing to overfit; the best of 48 still loses (-0.01R).
7. 2-4 trades a week? About 6 a week over four markets. Frequency is not the problem.
8. Enough evidence for paper trading? **No.**

## 2. The champions' methods, US stocks, mid-2005 to March 2026
One account: at most 10 open trades, 5 new a day. 16 versions each.

| Method | Trades | Win | Avg | 90% range | Double costs | Walk-forward (rolling / anchored) | Versions up | Beats random entries |
|---|---|---|---|---|---|---|---|---|
| **Luk pullback** | 311 | 25% | **+0.27R** | -0.07 to +0.63 | +0.19R | +0.04 / +0.04R | 13 of 16 | Unclear: p 0.02-0.09 |
| Kullamagi breakout | 2,328 | 41% | -0.02R | -0.08 to +0.05 | -0.06R | -0.02 / -0.04R | 0 | No |
| Law first dip | 405 | 25% | -0.05R | -0.25 to +0.17 | -0.18R | -0.17 / -0.09R | 0 | No |
| Episodic pivot | 1,832 | 39% | -0.06R | -0.13 to +0.02 | -0.15R | -0.04 / -0.01R | 7 of 16 | No |
| Kell wedge pop | 2,594 | 27% | -0.08R | -0.13 to -0.02 | -0.16R | -0.02 / -0.13R | 0 | No |
| Shorting the bounce | 1,273 | 31% | -0.10R | -0.21 to +0.01 | -0.15R | -0.18 / -0.18R | 0 | No |
| VCP breakout | 1,916 | 27% | -0.11R | -0.18 to -0.03 | -0.25R | -0.08 / -0.09R | 0 | No |

**Luk's rule in detail**
- It copies the published study closely. Entered at the close, 2016 on: 281 trades, 25% wins, +13.5% / -2.9%. [published]: 287 trades, 29%, +14.3% / -2.9%. That study includes dead companies and quotes, and earned 12% a year.
- Three trades (MARA 2023, PLUG 2014, LXRX 2021) make all the profit. Without them: -0.01R.
- 8 of 21 years up. Longest losing run 19. At 0.5% risk: about 1.8% a year, worst fall -21%.
- Fails: range above zero, overfitting (37%, limit 20%), deflated Sharpe (25%, or about 0% by the auditor's stricter count; needs 95%), Hansen (p = 0.45), strict random test. It would take about 23 years of results like these to be 95% sure; we have 21.
- **On FTMO: 13 trades in 20 years** on its US shares. On coins it lost 0.76R a trade (102 trades).

**What this does not say.** It does not show that the champions have no skill. It shows that their public rules, followed mechanically, do not explain their results. Luk made 940 trades in 2025; the rule finds about 15 a year. Stock choice, themes, intraday entries, adding to winners and exposure up to 280% are not in the test.

## 3. Which methods gave the strongest evidence
- **Strongest:** blind rebuild, second feed, walk-forward, random and shuffled comparisons, deflated Sharpe. They attack different mistakes, and they agree on S0.
- **Weakest alone:** overfitting probability (passes a set of losers), crisis slices (too few trades), and several engines on the same data (agreement is not accuracy).
- **Where they disagree:** Luk's rule looks good on average, at double costs, across settings and in all 9 cross-validation paths. It fails every test that asks "could a few lucky trades do this?" With this much profit in three trades, the second group is the one to trust.

## 4. Mistakes found on the way
- A switched-off VWAP filter in Luk's rule, found because two settings gave identical results. Fixed.
- VectorBT measures stops from the bar's close by default. Corrected.
- The second feed runs an hour late in US summer. Corrected.
- My first random-entry test was too easy; the auditor caught it. Replaced, and two rules lost their only good mark.
- The FTMO-shares table (`reports/champions_ftmo.csv`) shows the episodic pivot at +0.41R on 58 trades. That list is today's famous names; on all other stocks the rule loses 0.07R. Hindsight, not evidence.

## 5. Not done
Dead stocks are missing (results flattered, size unknown). FTMO's own spreads are assumed. LEAN, Zipline and the MT5 tester were not used. Six champion rules were not rebuilt by the auditor. Micro-cap shorts, options and intraday stock entries could not be tested. Live paper trading of these rules was not started, because none earned it.

Run again (lab environment): `research/lab/s0_run.py`, `research/lab/s0_engines.py`, `research/lab/s0_compare.py`, `research/champions/run.py`, `research/champions/ftmo.py`. Tests: `tests/test_lab_stats.py`, `tests/test_champions.py`.
