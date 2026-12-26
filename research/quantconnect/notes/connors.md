# Connors notes: QuantConnect pages (35 of 35 read)
"ns" = not stated on the page. "Costs/dead" = costs and failed companies included?

| file | rule or lesson, exactly | period, universe | result the page states | benchmark | costs/dead | usable by us |
|---|---|---|---|---|---|---|
| 15256 momentum+volume | 12m return quintiles (text says deciles), top 1% by "turnover" long/short, hold 3 months. Code divides shares by volume, i.e. inverse turnover | ns; NYSE+NASDAQ | ns | ns | ns/ns | no: no result, code inverted, 12m momentum rejected |
| 15260 idio skew | long lowest 5% expected idiosyncratic skew, monthly | Jul 2009-Jul 2019; 200 liquid | Sharpe 0.947 | SPY 0.87 | ns/ns | no: small margin, monthly |
| 15262 FF5 | rank on book/share, equity, op margin, ROE, asset growth; long 5 short 5, 30 days | Jan 2010-Aug 2019; high dollar volume, price>5 | ~6.8%/yr, DD 19.8% | ns | ns/ns | no |
| 15267 G-score | low book-to-market tech, 7 fundamental points, long G>=5 | Apr 2016-Sep 2020 | Sharpe 0.609 | QQQ 1.002 | ns/ns | no: lost to benchmark |
| 15294 optimal pairs | Ornstein-Uhlenbeck entry/exit on a pair, refit quarterly | 5 years; pair names ns | Sharpe 0.815, 12 trades | SPY 0.612 | cost parameter in model; fees ns/ns | no: short leg, 12 trades |
| 15300 pairs | 4 closest pairs (SSD, 1y), 2 sd divergence, 6m | ns | ns | ns | ns/ns | no |
| 15304 residual momentum | 36m regression on FF3, sum of 12m residuals (skip 1) / sd; long top 10% short bottom | ns; top 10% cap of 400 liquid | ns | ns | ns/ns | no: no result |
| 15306 ROE | top/bottom decile by ROA (title says ROE), monthly | ns; all US | ns | ns | ns/ns | no |
| 15308 sector momentum | 3 of 10 sector ETFs by 12m momentum, monthly | ns | ns | ns | ns/ns | partly: sector-strength filter idea only |
| 15337 accruals | long low accruals, short high, yearly | ns; US | ns | ns | ns/ns | no: page says not live-implementable |
| 15343 book-to-market | top 20% cap, top 20% B/M, cap weighted, yearly | ns | underperforms (figures ns) | S&P 500 | ns/ns | no |
| 15345 CAPM alpha Dow | 2 highest 21-day alpha, monthly. Code regresses benchmark on stock, so intercept is not the stock's alpha | from Mar 2015; today's Dow list | 2015: -15.46%; margin call | ns | ns / today's members | no: bug, survivor list |
| 15348 intraday ETF momentum | sign of first 30 min, trade last 30 min | 2015-Aug 2020; SPY IWM IYR | Sharpe -0.628 | 0.582 | ns/na | no: intraday, failed |
| 15352 liquidity | smallest-cap quartile; long lowest 5% turnover, short highest | ns | ns | ns | ns/ns | no: small caps |
| 15354 country reversal | long 4 worst 36m country ETFs, short 4 best, every 3 years | ns; 19 ETFs | ns | ns | ns/ns | no |
| 15355 PCA stat-arb | 3 components of log prices; buy residual z<-1.5, weight by 1/|z|, rebalance 30 days | Jan 2010-Aug 2019; 20 most traded, price>5 | >6%/yr, DD ~49% | ns | ns/ns; comments say code trades only GE and SPY | partly: residual-dip idea; this evidence is very weak |
| 15357 momentum + market state | if Wilshire 5000 12m return >0: long 20 winners, short 20 losers (6m), monthly; else bonds | 2011-Aug 2018; NYSE+NASDAQ >$1 | ns | ns | ns/ns | partly: market-state definition only |
| 15358 style momentum | long best, short worst of 6 style ETFs (12m), monthly | 2001-Aug 2018 | ns | ns | ns/na | no |
| 15361 country momentum | top 5 of 35 country ETFs by 6m, monthly | 2002-2022 | beat equal weight by "around 90% per annum" (not credible) | equal weight | ns/na | no |
| 15362 REIT momentum | top third by 11m lagged return, quarterly | ns | ns | ns | ns/ns | no |
| 15363 small momentum portfolio | 10 best long, 10 worst short, yearly. Code computes (oldest-newest)/newest, so it buys LOSERS | ns; top 75% cap | ns | ns | ns; data blacklist | no: sign bug |
| 15364 momentum large caps | best 12m of 50 largest, monthly | ns | ns | ns | ns/ns | no: rejected by us |
| 15368 small-cap premium | 10 smallest, yearly | ns | ns | ns | ns/ns | no |
| 15379 CAPE countries | cheapest third by CAPE, only if CAPE<15, monthly | ns; 26 country ETFs | ns | ns | ns/na | no |
| 15728 F-score | F-score >=8 (>7), sector-weighted, price>$1; later yearly version | Jul 2020-Jul 2023; US | 43.2%/yr, Sharpe 1.139, DD 29.9%; 95% CI overlaps SPY | SPY 14.4%, 0.722 | slippage model, spread control / ns; commenter: fails with dollar-volume floor | no: illiquid names |
| 15927 NIFTY/USDINR | rotate to recent leader, window 3-30 days optimised | 16 years | Sharpe 1.3, 42x | NIFTY 0.7, 7x | ns/na | no: not our markets, tuned |
| 15931 diversification | 50% SPY, 50% asset least correlated (120d), daily | from Jan 2019 | Sharpe 0.813, DD 17.9% | SPY DD 35% | ns/na | no: allocation |
| 17896 Kavout sector rotation | paid factor scores summed by sector, 2x, monthly | Mar 2023-Aug 2024; 50 largest | Sharpe 1.679, 52.9%/yr, DD 17.9%, beta 1.727 | ns | ns/ns | no: paid data, short bull window |
| 18444 ORB stocks in play | 20 highest first-5-min volume vs 14-day; break of 5-min range; stop ATR-based; exit at close | 2016 only; 1000 liquid, >$5, ATR>$0.50 | Sharpe 2.396, beta -0.042; commenters: other years weak, ~17% wins | SPY Sharpe 0.836 | fees ns in text; commenters flag costs/ns | no as written (intraday); relative volume idea only |
| 20937 conversion arbitrage | stock+put-call on Mag 7 | Jan 2023-Jun 2026 | 7.5%/yr, DD 1.1%, Sharpe -0.08 | SPY 0.902 | bid/ask used | no: options |
| 21066 volume periodicity | top fifth of 100 most traded by volume periodicity, weekly | Jul 2021-Jul 2026 | Sharpe 0.792 | SPY 0.406 | ns/ns | no: paid tick dataset |
| 21160 capital-gain momentum | no dividend 12m, 11m momentum (skip 1) above NYSE 95th pct, monthly | Jul 2016-Jul 2026; 1000 liquid, ex finance/utility | Sharpe 0.602; 23/25 settings beat | SPY 0.552 | ns/ns | no: thin edge, momentum, crash risk |
| 21634 short weak foreign vs SPY | long SPY, short low-ROE foreign >$10bn | Oct 2009-Oct 2026 | 3.16%/yr, beta 0.01 | ns | ns/ns | no |
| 21678 regime pairs | 5 closest S&P pairs, 2-regime reversion, 2 sd, exit on revert or half-life, next open | Nov 2021-Nov 2026; S&P 500 | 5.56%/yr, beta 0.01; lookback 8-16m gives 1-4% | ns | costs ns / closes delisted | no: shorts; lesson: result hangs on which names |
| 9031 Ichimoku energy | lagging line crosses cloud, long/short | 2015-Aug 2020; 10 largest energy, point in time | Sharpe -0.31 | XLE -0.083 | ns / avoids look-ahead | no: failed |
| 9268 ETF arbitrage | IVV/SPY intraday spread 0.02% | Aug 2015-Aug 2020 | Sharpe -0.447 | 0.732 | ns/na | no |

## Ideas (best first). None of these pages gives real evidence for any of them.

1. Relative-weakness dip (adds different trades). Universe: the 50 most traded as of each date. x = stock's daily return minus the equal-weight average of the 50. z = 5-day sum of x / (sd of daily x over prior 60 days * sqrt5). Signal: z < -1.5, close above 200-day average, market RSI-2 NOT under 10, no DIP/RSI-2/DOWN3 signal on that stock. Buy next open, sell after 5 days, stop 2.5 ATR.
   Why: single-stock moves without a market move may be forced selling that reverts. Could fool us: the drop is often news that keeps drifting; survivors; past years used up, so paper evidence decides. Source: 15355 (idea only), 21678.
2. Volume split on existing dip signals (supports DIP, market dip, DOWN3). Signal-day volume / 14-day average: compare R below 1.0, 1.0-2.0, above 2.0. Fix the direction before the run: quiet dips do better.
   Why: heavy volume suggests news. Could fool us: with 3 buckets x 3 rules something will look good; market-wide dips are all heavy volume, so judge volume relative to the 50-stock median too. Source: 18444 and 15256 (volume marks attention; neither tests dips). Differs from the footprint test, which used zones near entry.
3. Sector strength on dips (supports DIP, market dip). Label each dip by whether its sector's 6-month return (average of members, or sector ETF as signal only) ranks in the top 3 of sectors. Compare R; no rule change unless the gap holds in 2005-15 and 2016-26.
   Why: dips in favoured sectors may be bought back sooner. Could fool us: it mostly means "long tech in 2016-26". Source: 15308, 17896 (neither tests this).

## Most useful lesson
Do not trust a page's rule or number without reading the code: 15363 buys losers while called momentum, 15345 regresses the wrong way, 15256 inverts turnover. Many pages state no result, and costs are mostly unstated.
