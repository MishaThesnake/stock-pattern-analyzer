# How the US Investing Championship traders say they trade (researched 2026-12-20)
Sources are interviews and write-ups, mostly second-hand. Returns are the organiser's. Nobody here published audited trade lists. Rules as code: `research/champions/rules.py`; exact wording and pass marks: `research/lab/PROTOCOL.md`; results: `research/lab/REPORT.md`.

| Trader | Result | What they do | Their own numbers |
|---|---|---|---|
| Martin Luk | +970% (2025, stocks) | Strongest fast stocks (moves 5%+ a day), EMAs stacked 9>21>50; buys the dip into the rising 9 or 21 EMA or anchored VWAP once it is reclaimed; stop at the low, never over half the daily range; sells 10-15% at 3-5R, trails the 9 EMA | 940 trades, 731 lost (22% wins); ~0.5% risk; up to 280% exposure; -26.6% in Dec 2025; 18 losses in a row in 2024 |
| J Law (Law Wai-Sum) | +354% (2024), +252% (2025), $1M+ division | A catalyst and a heavy-volume burst first, then the first quiet pullback where the old high and the 20-day band meet; wants several reasons at one price | 40-50% wins, winners 3-10R, stop 3-5%, ~200 trades a year; example risk 0.35% |
| Oliver Kell | +941% (2020) | Price cycle on the 10 and 20 EMA: wedge pop, first EMA crossback, base n break; trims ~30% above the 10 EMA; only when the index is above its 10 EMA | at most 0.5% risk on a new trade, adds to winners |
| Kristjan Kullamagi | self-reported, not a contest result | Breakout from a tight range after a big run; episodic pivot (big news gap on huge volume); parabolic short. Stop at the day's low, sells part after 3-5 days, trails the 10 or 20-day average | Luk says ~80% of his style comes from him |
| Tito Adhikary | +2,115% (2025, options allowed) | Call options on volatility-contraction breakouts | no public risk rules found |
| Ty Rajnus | +382% (2025) | All short, systematic day trades in tiny companies that are about to issue shares | not possible on FTMO |
| Mark Minervini / David Ryan | +335% (2021) / three-time winner | Trend template plus a tightening base (VCP), breakout on volume, tight stop | Law beat Minervini's division record |

What they share: only the strongest stocks, entries close to support so the stop is tiny, about 0.3-0.5% risk, most trades lose, a few huge winners pay for everything, hands off when the market is weak, and large exposure when it is working.
What the contest hides: most entrants lose, monthly reporting is voluntary, and leaders often give back hundreds of points (Luk +1,358% in November to +970% in December 2025).

Published test of Luk's rules on professional data with dead companies included: github.com/rootchunhe/martin-luk-backtesting (2016 to Aug 2026, unofficial, code open). 27 trades a year, 29% wins, +2.1% a trade after costs, 12% a year, ten trades made 111% of the profit; buying at the open's first dip, as he does, made nothing after real spreads.

Sources: tradepiko.com/blog (martin-luk, j-law, oliver-kell, qullamaggie), americancompound.substack.com, completetradersedge.com, businesswire.com/news/home/20260202090143.

# The 2026 leaders (researched 2026-12-20)
Official US Investing Championship board to 31 Oct 2026 (financial-competitions.com; 712 entrants, 85 in profit at nine months): Martin Luk +2,115%, Victor M +389%, M Suk Capital +238%, Elijah Majdalani +137%, Adam R. Graham +109%, Tyler Lorenzen +97%; $1M+: Jandy Lam +91%, George Tkaczuk +24%; enhanced $1M+: Vikash Raniga +109%. No public method found for Victor M, M Suk, Majdalani, Lorenzen, Lam, Tkaczuk or Raniga. No trader published dated entries and exits.
| Trader | Source | Method |
|---|---|---|
| Martin Luk | second-hand (completetradersedge.com, tradingresourcehub.substack.com) | First pullbacks into rising EMAs or anchored VWAP, ~20% wins in 2026, ignores fundamentals. Shorts a stock under falling 21/50 EMAs after a weak rally, stop at the day's high, 0.5% risk |
| Clement Ang (+150%) | his own page, tradezella.com/strategies/price-cycle-continuation-failed-base-strategy | $50M+ traded a day, 3%+ daily range, strong against market and group. Correction, push back over the 10/20 EMA on volume, tight quiet base, buy the breakout or the 10 EMA. Sells a third at 2 daily ranges, a third 8-10 ATR above the 50-day, rest under the 10/20 EMA. Shorts failed breakouts of former leaders only in a weak index |
| Flanders, Kullamagi | second-hand | Earnings gap of 10%+ on 2-3x volume with strong sales and EPS growth, no big run before; exit under the 10/20-day. Flanders: 489 trades, 30.5% wins in 2025 |
| Vibha Jha | second-hand | Buys the Nasdaq fund once a 10-15% pullback turns up; out after two closes under the 21 EMA |
| O'Connell (+254%, 2024) | second-hand | Leaders of the year's theme, pullbacks to the 21/50-day |
Turned into daily rules and tested in round 3, see findings.md.
