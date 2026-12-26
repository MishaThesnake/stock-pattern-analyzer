# Independent audit, 2026-12-20

**Verdict.** The two rules I rebuilt are coded honestly and I found no look-ahead. S0 loses money after costs. LUK is not proven: its whole profit is 3 of 311 trades. No rule deserves the label "worth paper trading" under the protocol's own marks.

## Part 1: blind rebuild, before costs (by year: `s0_blind.txt`, `luk_blind.txt`)
| Rule | Trades | Win | Avg R | Avg % |
|---|---|---|---|---|
| S0 BASE, 4 markets, both sides | 7,202 | 36.1% | +0.005 (standard error 0.016) | +0.006% |
| LUK, next open | 282 | 26.6% | +0.496 (0.341) | +1.47% |
| LUK, at the close | 383 | 26.9% | +0.401 (0.187) | +1.22% |

## Part 2: match with the lead's trades
- **S0: 7,202 of 7,202 entries match**, 7,046 with the same R. The other 156 are time exits: I leave at the close of hour 120, he leaves at the next open. Effect on the average: 0.0002R.
- **LUK at the close: 383 of 383 match**, 369 with the same R. The other 14 are the same day-15 timing choice.
- **LUK next open: only 128 shared** (154 only mine, 195 only his). One cause: I measured "stop 2-5% away" from the real entry price, he measured it from the signal day's close and then allowed 1-8% at entry. With his reading my code gives 323 of 323. The text allows both readings, but the 1-8% allowance is not in the protocol and should be stated. His reading gives the lower result (+0.307R against +0.496R before costs).

## Part 3: findings, most important first
1. **CONFIRMED. LUK's profit is 3 trades** (MARA 2023, PLUG 2014, LXRX 2021). After costs +0.266R falls to -0.009R without them, and profitable grid configurations fall from 13 to 8 of 16. The 204 trades whose real stop was 2-5% away average +0.057R; the 51 under 2% make 50R of the 83R total. My version leans the same way: without its best 5 trades it is at zero before costs (VKTX alone is +86R). The raw bars look like real moves, but none of these stocks is in the second price file on disk (`second_source.txt`), so they rest on one source.
2. **CONFIRMED. The random-entry test was too easy.** It ignores the 10-slot, 5-a-day limits and gives crowded days too much weight. With the same limits: KULL p 0.003 becomes 0.61-0.96, SHORT 0.000 becomes 0.22-0.23. Both lose mark 4. LUK goes from 0.024 to about 0.03 and still passes.
3. **CONFIRMED. Survivors only.** 0 of 4,530 tickers end before 2026. Long results are probably too high; the size cannot be measured with this data.
4. **CONFIRMED. The "FTMO US shares" table uses hindsight.** It is 46 of today's well-known names. PIVOT is +0.414R there and -0.068R on all other stocks; LAW +0.903R against -0.155R. Do not use it as support.
5. **CONFIRMED. Mark 9 (independent engines) is never scored in the code**, and six of the seven stock rules have no second implementation. VectorBT shares only 2,832 of 3,638 S0 entries.
6. **CONFIRMED. Mark 5 (overfitting under 20%) says little.** S0 passes it with 0 of 48 configurations profitable. When I planted a real edge in a whole grid it passed in only 3-8% of simulations (`power.txt`; figure filled in by the lead from the finished log). "Marks passed" counts should not be compared between rules.
7. **CONFIRMED, small.** LXRX met the $50M volume rule only because of one $629M day; it traded $6-10M a day at the signal, so 0.07% cost is too low there. LAW's stop uses 0.1 ADR, not 0.1 ATR. Stocks run from 2004, the protocol says 2011.
8. **SUSPECTED, small.** Buy-stop rules choose the strongest among orders that filled, which is not known at the open. Random choice instead moves KULL from -0.016R to -0.032R. The 1-week gap in the combinatorial test is short for trades held for months.

**Checked and clean.** Truncation test: 0 changed signals, stops or closed trades for all 7 stock rules (220 stocks, 4 dates) and S0 (48 dates). Sharpe, deflated Sharpe and PBO match my own code; SPA, Reality Check and path count (9) match the definitions. On noise SPA passes 4-8% of the time.

**Not checked.** Dead stocks, a second price source for the LUK winners, the true spread on small stocks, blind rebuilds of the other six stock rules, the S0 day-shuffle null and second price feed (read, not rebuilt), the crypto table. I found no saved evidence of the protocol's "lab must prove itself" run; `stats_check.py` and `power.py` cover only part of it.
