# Round 3: many different strategies (2026-12-20). Written and committed before any result.
The owner asked for plenty of strategies built from what the best traders of 2026 do, including fundamentals. Each family below has its own reason to work. Anything already tested in `knowledge/findings.md` is left out (turn of month, 12-month momentum, currency strength, index RSI-2, plain breakouts).

**Where the ideas come from.** Clement Ang's written method (tradezella.com, his own strategy page): G5, G7. Martin Luk's short side and "ignore the rest in weak markets" (second-hand): G6. Flanders and Kullamagi earnings gaps (second-hand): G1. CAN SLIM growth numbers (Jha, second-hand): G2, G3. Jha's index pullback (second-hand): G4. Published research, not a trader: G8 (drops without news reverse more than drops with news), G9 (rise before earnings reports). Where a source gave no number the number is ours. Traders use 5-minute entries; we use daily bars and wider stops, so these are our rules, not theirs.

**Data.** Same 50 most traded US stocks of each past date, renewed monthly. Earnings: Hugging Face `ZipLime/earnings-calendar` (apache-2.0, built from SEC filing times; growth figures from 2009). Its growth figure is sometimes filed days after the press release that announced it; G1 and G2 assume it was in the release. G3 waits for the filing. Indices: 12 from Stooq.
**Years.** G1, G2, G3, G8, G9 need earnings: build Jul 2010-2016, check 2017-11 Mar 2026. Others: build 2005-2015, check 2016-11 Mar 2026 (indices to 18 Dec 2026).
**Costs.** Stocks 0.07% a side and 0.022% a night, also for shorts (FTMO charges shorts about 0.018% and they owe dividends). Indices 0.02% a side and 0.026% a night.

**Families** (next-open entry, at most 8 open and 3 new a day, strongest first unless stated; hold in trading days)
- G1 earnings gap: first session after a report opens 4/8%+ up, closes at or above its open, revenue growth at least 10/25%, price up less than 30% in the 30 days before; hold 20/60; stop 2/3 ATR.
- G2 growth surprise drift: first session after a report closes 2%+ up, EPS growth at least 25%, revenue growth at least 10/25%, surprise (sue) any/at least 1; hold 20/60; with/without exit under the 50-day; stop 3 ATR.
- G3 growth leader pullback: last filed report (within 100 sessions) has EPS growth of at least 20% and revenue growth of at least 15/25%; above the 200-day; within the last 5 days the low came within 0.5 ATR of the 50-day; closes above the previous high and the 50-day; stop 2/3 ATR; hold 20 or exit under the 50-day; market filter off/on.
- G4 index pullback: index above its 200-day, 5/8%+ below its 50-day high within the last 5 days, first close above the previous high; stop 2/3 ATR; hold 10/20.
- G5 failed leader SHORT: was within 5% of its 120-day high in the last 40 days, 20-day average now falling, high reaches the 20-day EMA but it closes below it and below its open; volume any/below average; market any/below its 50-day; stop 1.5/2.5 ATR; hold 10/20; weakest first.
- G6 weak-market SHORT: market below its 200-day; close < 21 EMA < 50 EMA, both falling over 5 days; high within 1% of the 21 EMA in the last 3 days; close under the previous low; weakest 30/50%; stop 1.5/2.5 ATR; hold 5/10.
- G7 hidden strength: market down 2/4%+ over 10 days while the stock is up, and it is within 10% of its 250-day high; closes above its last 5 closes; stop 2/3 ATR; hold 20/60.
- G8 panic without news: stock above its 200-day falls 2.5/3.5+ ATR in 5 days with no report in the last 5 sessions; hold 5/10; stop 2.5/3.5 ATR; market filter off/on; biggest fall first.
- G9 before earnings: buy 5/10 sessions before the expected report (last year's date plus 364 days) and leave one session before it; strength rank any/at least .5; market filter off/on; stop 3 ATR.

**Choice.** Best average/standard error on the build years. If that is not above zero there with doubled spread and commission, or has under 40 trades, the family stops and its check years are not opened.
**Pass marks on the check years, all needed:** (a) 80% month-bootstrap range above zero; (b) above zero with doubled spread and commission; (c) beats 90% of 200 random accounts, on the same days and on shuffled days; (d) above zero without its three best trades; (e) at least 60% of the family's settings above zero. For shorts and indices the random accounts use the same direction and markets.
**Also needed to add it:** monthly results correlated under 0.6 with every strategy we already run, so it is really a different one.
**Last look.** Families that pass all marks are run once, unchanged, on 12 Mar-18 Dec 2026 from the second source (earnings file ends 4 Sep 2026). Reported whatever it shows.
Nine more families on years that were seen before: one false pass would not be surprising. A pass means the paper test only, never `LIVE`.
**Controls, reported only:** G1 and G2 without the growth numbers; G8 with a report in the last 5 sessions.
