# Sizing and ranking ideas from recent books and authors (25 Dec 2026), written before any result
Account: RSI2, DIP and STOCH together, own exits, limits.py, limit 3 and limit 5 open trades. 50 most traded US shares, today's companies only, 2005-15 and 2016-11 Mar 2026.
Each start (every 5 trading days) begins with no open trades and takes only new signals. Judged: passed BOTH FTMO steps within 504 trading days (24 months), and failed (10% total, or 5% in a day, lows counted). Only starts with 504 days of data after them, so nothing is left out. Step 2 is a fresh account from the next day.
Ideas, one setting each:
- CUSHION (Carver: bet less as you lose; Grossman-Zhou): risk at entry = 1% x what is left of the 10% loss room, never above 1% or under 0.25%.
- NEAR (prop-challenge guides): half risk once the account is within 2% of the target.
- BOTH: the two together, multiplied.
- STORM (Alvarez): half risk while the market line's 100-day volatility is above 20% a year.
- WILD (Alvarez): more signals than places -> the share with the highest 100-day volatility first. CALM: the lowest first. LOT: drawn by lot (10 draws), to see whether the order matters at all.
Baseline: flat 1%, strongest share first. For the four sizing ideas also a FLAT TWIN: flat risk equal to the idea's own average risk.
BETTER = more passes and no more failures than the baseline in all four cells (2 limits x 2 periods), and for sizing ideas the same against the flat twin. SAFER = fewer failures in all four cells and passes at most 3 points lower, and no worse than the twin on failures. Anything else: not adopted. No second round. The owner chooses risk; nothing here changes the alerts.
