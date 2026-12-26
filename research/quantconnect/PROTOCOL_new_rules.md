# Eight swing rules found on QuantConnect (written 25 Dec 2026, before any result)
Source: 463 of about 510 strategies listed on quantconnect.com/strategies, about 30 descriptions read, and the forum. Chosen because they are daily, long, use only price and volume, and are not on our rejected list. Settings are the published ones; where the page gave none, the usual one is used and marked *. One setting each, no tuning.
Data, entry, costs: as in quantconnect/PROTOCOL_third_strategy.md (50 most traded US shares of the time, failed companies included, buy at the next open, 0.07% a side, 0.022% a night). All need SPY above its 200-day average (ours*), except WKRSI.
| Id | Source | Signal at the close | Out | Stop | Places / new a day |
|---|---|---|---|---|---|
| BAND | forum 17868 | close under (10-day high - 2.5 x 25-day average range), close in the lowest 30% of the day's range, above the 200-day | close above the previous high, close under the 200-day, or 10 days* | 2.5 ATR* | 8 / 3* |
| LOW10 | strategy 690 | close in the lowest 10% of the day's range or a 10-day closing low, close above its close 252 days ago | 10 days | 2 ATR(14) | 8 / 3* |
| BOLL | strategy 659 | close under the lower Bollinger band (20, 2), RSI(14) under 30*, 3%+ under the 60-day closing high, above the 200-day | close at the 20-day average, close under the 200-day, or 20 days* | 2.5 ATR* | 10 / 3* |
| WKRSI | forum 18219 (Connors) | last session of the week, weekly RSI(2) under 20, SPY up over 126 days; the 10 calmest by 100-day volatility | weekly RSI(2) over 80 at a week's end, or 60 days* | 10% | 10 / 10 |
| SQZ | strategy 739, daily here* | close above the upper band (20, 2), band width in the lowest 30% of 100 days, 50-day above 200-day | close under the 50-day | 3 ATR | 8 / 3* |
| CLEN | forum 10493 (Clenow) | each Wednesday the 3* best by 90-day regression slope x R2, above the 100-day, no 15% gap in 90 days | close under the 100-day, or 60 days* | 3 ATR* | 8 / 3 |
| STOCH | forum 11837 | strongest 15%, above the 200-day, stochastic(5) 30 or less | strength under 85%, or 20 days* | 2.5 ATR* | 8 / 3* |
| CONT | strategy 202 | RSI(3) above 70 two days running, above the 21-day | RSI(3) under 30 two days running and under the 21-day, or 60 days* | 3 ATR* | 8 / 3* |
Rank when too many: our strength score, except WKRSI (calmest), BOLL (furthest under the band), CLEN (its own score).
PASS needs all: above 0R in 1999-2004, 2005-15 and 2016-Mar 2026; one-sided 5% / 17 lower bound above 0 (9 rules tried on this data before, 8 now; whole months redrawn, 10,000 times); better than 90% of 200 random accounts buying shares above their 200-day average (CONT: 21-day) on days with SPY above its 200-day. PAPER TEST: the same with a plain one-sided 5% bound. Anything else: rejected, no second round.
Also shown, not judged: R with the entry 0.25% worse, trades a week, share of the rule's weeks in which RSI-2, market dip and three down days had no trade.
