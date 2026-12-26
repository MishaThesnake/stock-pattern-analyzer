# Seven new ways to test five rules (25 Dec 2026), committed before any result
Rules, unchanged: RSI2, DIP (market dip), DOWN3 (three down days), GAP (gap up), STOCH (strong-stock pullback). Code: quantconnect/third_strategy.py and qc_new_rules.py. Simulator: qc_new_rules.simulate (stop works from the entry day, costs included). Own data, signals 2005-02 to 11 Mar 2026: today's companies only, so results are flattered. These tests ask "does it break?", they cannot prove a profit.

| Test | What is done | Mark |
|---|---|---|
| T1 other shares | same rule on shares ranked 51-200 and 201-500 by money traded at that date (RSI2, DOWN3, STOCH, GAP never tried on 201-500) | above 0R in both groups |
| T2 scrambled market | the days of each year are shuffled, the same order for all shares and the market line, 200 times: same days, no real sequence | real result better than 95% of the scrambled ones |
| T3 price noise | every open, high, low and close moved at random by about 10% of a normal day's range, 100 times | at least 90% of runs above 0R, and the median keeps half of the real R |
| T4 messy trading | 20% of signals missed at random, and each entry 0 to 0.25% worse at random, 200 times | at least 90% of runs above 0R |
| T5 nearby settings | 27 each: three signal limits, three stops, three holding times | at least 75% above 0R |
| T6 new months | 12 Mar 2026 to now, second source | shown only: too few trades. DIP was looked at once before on these months |
| T7 Australia | the 50 most traded of 198 Australian shares, signals from Oct 2024 (the file starts Jul 2023) | shown only: short period |

Verdict = number of T1-T5 passed. No setting is changed after this run, and no rule goes live because of it.

## Ten methods and their own accuracy (added the same day after the owner asked for ten; only the unchanged base results had been seen)
M1 long history with failed companies (QuantConnect, already run: above 0R in all three periods). M2 random traders: 200 accounts buying at random days shares that meet the rule's own standing conditions (trend and strength), same exits and count; mark: better than 95%. This replaces the earlier, easier comparison, where STOCH's random accounts could buy shares its exit sells at once. M3 walk-forward: each year from 2010 use the setting with the best average of the 5 years before (T5's 27); mark: average above 0R and at least half the years above 0R. M4 = T1. M5 = T2. M6 = T3. M7 = T4. M8 = T5. M9 luck range: months redrawn 10,000 times; mark: 90% range above 0R. M10 every period: seven 3-year blocks from 2005; mark: at least 5 of 7 above 0R. T6 and T7 are shown only.

Accuracy of M2 to M10: each judges 30 FAKE strategies (random picks among strong uptrend shares, up to 2 signals on random days, stop 2.5 ATR, out after 10 days) and 30 REAL ones (the same, but some picks are swapped with foresight for shares that rise, sized once to add about 0.10R). A fake that passes or a real one that fails is a mistake. Accuracy = average of the two hit rates; 50% is a coin toss. Fakes have only a stop and a holding time, so M3 and M8 use 9 settings. M5, M6 and M7 use 100 runs each. M1 cannot be measured this way. The accuracy holds for an edge of this size and about this many trades only.

Correction after the first run (25 Dec 2026): the accuracy check of M5 was wrong. Made-up strategies kept the shares picked from real prices, and shuffling a year moves gains from before the pick to after it (scrambled average +0.13R for fakes that really make +0.02R). Now they pick again inside each shuffled market, without foresight, as our five rules always did. The first M5 accuracy (53%) is void. Nothing else was changed, and no result of our five rules is affected.
