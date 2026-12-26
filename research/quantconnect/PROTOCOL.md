# Ideas from QuantConnect's public pages, tested on our rules (written 25 Dec 2026, before any result)
Data: our own US shares, 50 most traded at each date, 2005 to Mar 2026, today's companies only, our costs. All these years were used before, so nothing here can PROVE a rule. A pass means: record it on paper trades. No setting is chosen from the results.
Trades: RSI2 (dip), DIP (market dip), DOWN3 (three down days), each with its rules unchanged.
**A. Neighbours of DOWN3.** Down days 2/3/4, strength 0.6/0.7/0.8, stop 2/2.5/3 ATR, longest hold 7/10/13: 81 cells. HOLDS if at least 90% of cells beat the average result, with that cell's own exits, of every share in the same trend and strength group on the same signal days. Also shown: the share of cells above 0R. Run again on QuantConnect with failed companies, where the same mark decides. It can only lower our trust in DOWN3.
**B. First-day stop.** RSI2 and DIP with and without a stop on the entry day, then RSI2 again on QuantConnect. RSI2 HOLDS there if its average stays above +0.05R; below that it goes back to WATCH ONLY.
**C. Tags.** The same trades split in two by what was known at the signal close; the direction is fixed now.
| Tag | Expected to be better |
|---|---|
| FEAR | VIX above its 50-day average |
| SPIKE | VIX above the 90th percentile of its last 504 days |
| QUIET | share's volume below its 14-day average |
| SECTOR | share's sector in the top 3 of 6-month return |
| BTC | Bitcoin above its 50-day average and up over 20 days, last UTC day finished before the US close (our data: from Aug 2017) |
| EXPIRY | entry in the week of the third Friday |
WORTH RECORDING needs both: better in 2005-15 and in 2016-26 (BTC: to 2021 and from 2022), and a one-sided p, whole months redrawn, under 0.05 / 18 (6 tags x 3 rules, whatever the verdicts), 10,000 redraws. Fewer than 40 trades on a side in either period: no verdict. A miss means "not shown", not "no effect". Shares without a sector in the S&P 500 list are left out of SECTOR; the list is today's.
**D. New rule WEAK.** 5-day return against the average of the 50, divided by its 60-day spread, below -1.5; close above the 200-day; market RSI-2 not under 10; SPY-style market line above its 200-day. Three weakest a day, 8 places, 5 days, stop 2.5 ATR. Run only on QuantConnect, failed companies included. PASS: above 0 in 1999-2004, 2005-15 and 2016-26; one-sided 5% / 9 lower bound above 0; better than 90% of 200 random accounts that buy members above their 200-day average on days when WEAK's market conditions hold.
**E. Sector cap.** All three together with at most 1, 2, 3 or any number open per sector: average R, worst day, deepest drop. Information only: no cap is adopted from this table.

Reviewed by Munger before any run; HOLIDAY was dropped for too few trades (about 7% of days).
