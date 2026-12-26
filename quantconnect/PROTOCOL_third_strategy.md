# Search for a third strategy (written 25 Dec 2026, before any result)
Data: QuantConnect US shares, listed and delisted; the 50 most traded by one-year average dollar volume, chosen monthly; price over $5. Entry at the next open. Costs 0.07% a side, 0.022% a night. All need SPY above its 200-day average. One setting each, no tuning.
| Id | Rule | Exit | Stop | Places / new a day |
|---|---|---|---|---|
| DIP | control, already checked: first day of the week SPY RSI-2 < 10, 6 strongest | 5 days | 2.5 ATR | 12 / 6 |
| BRK | our breakout: 20-day closing high, strongest 30% | close under the 50-day | 3 ATR | 8 / 3 |
| GAP | our gap up: opens 5%+ up, 2x volume, closes at or above the open | 60 days | 3 ATR | 8 / 3 |
| MOM | each week the 3 best 12-month returns, last month left out | 20 days | 3 ATR | 6 / 3 |
| HI52 | each week the 3 closest to their 52-week high | 20 days | 3 ATR | 6 / 3 |
| LOSE | each week the 3 worst 5-day returns among shares above their 200-day average | 5 days | 2.5 ATR | 6 / 3 |
| TOM | turn of the month: with 4 weekdays left in the month, the 3 strongest | 7 days | 2.5 ATR | 6 / 3 |
| IBS | close in the lowest 10% of the day's range, above the 50-day, 50-day above 200-day, strongest 30% | close above the previous high, or 10 days | 2.5 ATR | 8 / 3 |
| DOWN3 | three lower closes in a row, same trend and strength | close above the 5-day average, or 10 days | 2.5 ATR | 8 / 3 |
Strength = 40% 3-month + 20% each 6, 9, 12-month return, ranked among the 50.
Years: Mar 1999-2004 (never seen by us), 2005-2015, 2016-Mar 2026 (both seen before on survivors only, for BRK and GAP).
PASS needs all: average R above 0 in each of the three periods; one-sided 5% / 8 lower bound (whole months redrawn) above 0 over all years; better than 90% of 20 random accounts (same number of signals, random member shares, random days with SPY above its 200-day average).
PAPER TEST: the same with a plain one-sided 5% bound. Anything else: rejected. No second round of settings on this data.
