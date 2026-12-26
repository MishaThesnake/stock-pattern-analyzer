# Round 2: improved rules (2026-12-20). Written and committed before any strategy result.
**What was missing before**
1. Universe: FTMO's share list is today's winners (hindsight); the whole market is not what FTMO trades. Here: the 50 most traded US stocks of each past date (12-month dollar volume, renewed monthly).
2. Tiny stops let costs eat the edge (Luk, Kell, VCP). Here: stops of 2-3.5 ATR.
3. Profit comes from a few big winners, so some exits have no target, only a trail.
4. Champions stand aside in weak markets. Here: a market filter is a setting in every family.
5. Fair pass marks, checked on planted edges (`calibrate.py`).

**Data honesty.** These calendar years have all been looked at in other tests, so "check years" is weaker than truly unseen data. Survivors only (no Lehman); random entries from the same list carry the same bias, so beating them matters most. Dividends ignored. Final proof is paper trading.

**Families** (16 settings each, metals 8; long only; at most 8 open, 3 new a day unless stated; next-open entry; priority = strength rank)
- F1 market dip: first day in a calendar week that the market line's RSI-2 closes under 10/20; buy the 3/6 strongest; sell after 5/10 days; stop 2.5 ATR; market filter off/on.
- F2 leader pullback, wide stop: strength rank at least .7/.85, close > 50-day > 200-day, low touches the 21 EMA and the day closes above it and above its open; stop 2/3 ATR; exit close under 50-day, or trail 4 ATR; market filter off/on.
- F3 runner breakout: rank at least .7, highest close of 20/55 days; stop 2/3; exits and filter as F2.
- F4 gap drift: opens 3/5%+ up, closes at or above its open, volume 2x its 50-day average; hold 20/60 days; stop 2/3; filter off/on.
- F5 crypto Bollinger breakout: the 30 most traded coins of each day; close crosses above 20-day average + 2 deviations; Bitcoin above its 200-day off/on; rank at least .5 off/on; stop 2.5/3.5; exit close under 20-day, or trail 4 ATR.
- F6 metals runner: close > 200-day and 50-day > 200-day; highest close of 20/55 days; stop 2/3; exit close under 50-day, or trail 4 ATR.
- F7 quiet pullback after a burst (Law): within 10 days a rise over 2 ATR on 2x volume; then a day with volume under .8 of average and a close below the previous close; signal when a later day (within 3) closes above the previous high; rank at least .5/.7; stop, exits, filter as F2.
- F8 smooth leaders: first day of each week, the 3/6 highest 6-month return divided by volatility; hold 20/60 days; stop 3 ATR or 3 ATR trail; filter off/on.

**Years.** Stocks and metals: build Feb 2005-2015, check 2016 to Mar 2026 (metals to Dec 2026). Crypto: build 2018-Jun 2022, check Jul 2022 on.
**Choice.** In each family the setting with the best average/standard error on the build years. If its average is not above zero there with doubled spread and commission, the family stops and its check years are not opened.
**Pass marks on the check years (all needed for "paper-trade candidate"):** (a) 80% month-bootstrap range above zero; (b) above zero with doubled spread and commission; (c) beats at least 90% of 200 random accounts with the same slots and exits, both on the same days and on shuffled days; (d) above zero without its three best trades; (e) at least 60% of the family's settings above zero.
With 8 families, about one could meet a 10% mark by luck; all five together passed 0% of no-edge runs in calibration. A pass means paper trading only, never `LIVE`.
**Also reported, not marks:** stocks ranked 51-200 by volume, FTMO's own shares (hindsight), FTMO pass odds.

**Corrections after the first run (2026-12-20).** Two faults, fixed and everything rerun: a slot freed by a stop during the day was reused that same morning; AAPL, ABBV, ADBE and other names were missing from the source and were added from the second source (2010 on). The same six families passed before and after. F3's chosen setting moved from 55 to 20 days.

**Last look, written before opening it.** 12 March to 18 December 2026 comes from the second source (`data.stocks_long()`), which no round 2 rule has been run on. F1, F3, F4, F8 with their chosen settings, the 50 most traded of its ~500 names, run once. About 100 trades can only show whether the rules broke, not prove them. Whatever it shows is reported; no setting changes because of it.
