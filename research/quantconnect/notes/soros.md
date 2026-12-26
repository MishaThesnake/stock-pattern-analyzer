# Soros notes: calendar, earnings surprise, sentiment (31 of 31 files read)

"NS" = not stated. Results and benchmarks are as the page states them; none re-checked. File names drop `research__` and the trailing `__`.
"Failed cos" = whether failed companies are included. Where a page does not say, NS. Charts and images are not in the saved text.

| file | rule / lesson | period, universe | page result | benchmark | costs; failed cos | usable |
|---|---|---|---|---|---|---|
| 14843 regulatory alerts | Trade ETFs / BTC long or short on words or a model from regulatory alert titles | Sep 2021-Jul 2023; XLV, BTC, SPY, country ETFs | Sharpe FDA 0.76, crypto up to 1.036, SPY model -0.077, country 0.536; DD NS | XLV 0.161, SPY 0.111, URTH 0.014, EW ETFs -0.092 | costs NS; NS | no: paid data, short sample; crypto one sensitive to lookback |
| 14902 impactful news | Hold 30 minutes on news whose model score is far from its recent mean | 2021-Jan 2023; 10 largest QQQ names | Sharpe -0.659 | QQQ -0.14, EW -0.11 | NS; NS | no: intraday, lost |
| 15259 earnings quality | Yearly long top 30% / short bottom 30% on accruals, cash flow, ROE, debt | NS; US non-financials | NS | NS | NS; NS | no: yearly, long-short, no result |
| 15295 option expiry week | Buy OEF Monday of third-Friday week, sell on expiry day | 2007-Aug 2018; OEF | NS | OEF set, figure NS | NS; ETF | partly: easy to tag, no number |
| 15296 overnight | Buy SPY at close, sell next open | 20 years (dates NS); SPY | returns cancelled by costs; fees almost 25% of start cash | NS | IB fees in; ETF | no: costs kill it, not swing |
| 15301 pre-holiday | Hold SPY when a non-weekend holiday is within 2 days | NS; SPY | NS | NS | NS; ETF | partly: tag only |
| 15302 price + earnings momentum | Quarterly long 10 / short 10 on 3-month return + EPS growth rank | "same decade" (dates NS); top 100 liquid | Sharpe -0.268 | SP500 0.758 | NS; NS | no: lost. Code divides first by last price, ranking looks muddled |
| 15303 low P/E | Each January buy 10 lowest P/E | 2016-Jul 2019 | "significantly outperforms", no figure | S&P 500, NS | NS; NS | no: mostly small caps; code sorts dollar volume ascending (least liquid) |
| 15307 same-month seasonality | Monthly long/short on last year's same-month return | past 10 years; top 100 liquid incl. ETFs | Sharpe 0.128 (cited paper 1.88% a month) | SPY 0.773 | NS; NS | no: far below SPY |
| 15309 sector news sentiment | Monthly buy 3 sector ETFs with best 30-day news sentiment | 2017-Nov 2022; 25 sector ETFs | Sharpe 0.59 / 0.697 / 0.806 (three weightings) | SPY 0.564, EW 0.436, momentum 0.336 | NS; NS | no: monthly ETF rotation, paid data |
| 15310 sentiment style | VIX and put/call 1-month vs 6-month averages pick long/short value | 2010-Jul 2018; NYSE/Nasdaq top 3 size deciles | NS | NS | NS; NS | no: quarterly, no result |
| 15336 12-month cycle | Long/short deciles on January return a year earlier, monthly | NS; NYSE/AMEX large 30% | NS | NS | NS; NS | no: no result |
| 15349 January barometer | If January up hold SPY rest of year, else T-bills | NS; SPY | NS | NS | NS; ETF | no: yearly |
| 15350 January effect | Small caps in January, large caps otherwise | NS; 1,000 most traded | NS | NS | NS; NS | no: small caps |
| 15353 lunar cycle | Long EEM before new moon, short before full | 2004-Aug 2018; EEM | NS | EEM, NS | NS; ETF | no: no result, weak mechanism |
| 15369 SUE | SUE = (EPS - EPS 4 quarters ago) / sd of those changes; monthly buy top 5% | Dec 2009-Sep 2019; 1,000 liquid | Sharpe 0.602 vs SPY 0.43 in intro; 0.83 vs 0.88 in conclusion (page contradicts itself) | SPY, see left | NS; NS | partly: surprise measure without forecasts |
| 15377 turn of month | Buy SPY at month end, sell after 3 days | NS; SPY | NS | NS | NS; ETF | no: already failed our test |
| 15378 drug news | Wednesdays only, long/short intraday on news word score | "2020 crash" period; drug makers | Sharpe -1.619 | SPY -0.579 | costs in; NS | no: lost, intraday |
| 15536 hope vs fear | Chart of hopeful vs fearful words in S&P 500 news; no trading rule | early 2020 | NS | NS | NS; NS | no: no test |
| 15926 Twitter | How to download tweets | - | NS | NS | - | no: code only, page says API use deprecated |
| 15930 unemployment | Hold VB while unemployment rising | 2005-; VB | Sharpe 0.349, DD 44.5% | VB 0.379, DD 59.6% | NS; ETF | no: small caps, lower Sharpe |
| 15932 vaccine news | Buy on keyword news, hold days | Mar-May 2020; 12 biotech | DD 16.8%, PSR 96% (10.6 Sharpe version used look-ahead) | NS | NS; hand-picked | no: 3 months, picked list |
| 15934 election odds | 5-day odds change over 10% flips healthcare vs high-EPS | Mar-Jul 2020; top 100 | Sharpe 3.4, PSR 76.8% | NS | fees $4K on $100K; NS | no: 3 months, one event |
| 15936 Trump beta | Weekly hold lowest political-beta names | from Jun 2020 (end NS) | low 5.08% return, DD 9.5%; high 8.83%, DD 11.7% | NS | NS; NS | no |
| 17886 Congress trades | Weekly buy what Congress bought, inverse-volatility weights | NS | Sharpe 0.934 | SPY 0.7 | NS; NS | no: paid data |
| 18155 elections | Several election rules; authors rejected them | about 5-12 years | partisan sectors 0.798; industry 0.73 (failed over 12 years) | SPY 0.646; 0.582 | NS; NS | partly: lesson only. Flipped mapping also beat SPY, so the signal was not the cause |
| 18186 Amazon holidays | Hold AMZN 14 days before Black Friday and Prime Day, else SPY | 1998-2024 | Sharpe 0.51; 29/29 hold lengths beat SPY; put version 0.722 (2012-24) | SPY 0.303; 0.657 | NS; one surviving winner | no: AMZN chosen with hindsight, options |
| 19465 Fear and Greed filter | Markov 2-state model on the index; block random trades in the non-fear state | Jul 2015-Apr 2025; SPY, minute entries, flat at close | net profit higher for 18/21 (85.7%) random seeds; size of gain NS | same trades without filter | fees removed; ETF | partly: idea only, intraday, not swing dips |
| 20966 filing stability | Monthly hold 25 of top 100 with least-changed filings, max-Sharpe weights | Jan 2020-Jun 2026 | Sharpe 0.558; only 9/25 settings beat SPY | SPY 0.533 | NS; NS | no: weak, paid data |
| 21382 momentum outliers | Daily hold liquidity outliers that are also 9-month momentum outliers | Sep 2021-Sep 2026; US stocks | Sharpe 0.525; 42/42 settings beat SPY; DD NS (a commenter says very large) | SPY 0.363 | NS; NS | no: momentum already rejected |
| 21469 Senators | Equal-weight stocks Senators disclosed buying in last 30 days | Sep 2021-Sep 2026; US common stock | Sharpe 1.054; 20-40 day holds 0.840-1.264, jumpy | SPY 0.363 | NS; NS | no: paid data; one-day change in hold moves Sharpe a lot |

## Ideas (best first)
The pages give no proof for any of these on large-share dip buys. Each is a tag to record, not a rule to adopt. All past years are used up, so only new paper trades count as evidence.

1. **Fear tag on dip buys.** On each RSI-2 dip and market dip signal day record fear = VIX close above its own 50-day average. Compare average R, fear vs not. Supports: RSI-2 dip, market dip. Why real: forced selling may overshoot and bounce. Could fool us: dips mostly occur with VIX up, so the no-fear group may be tiny; the proxy is one of seven index parts and is not what the page tested (its test was intraday, random entries, no fees; its 0/1 state labels are also not guaranteed to mean fear). Source: 19465.
2. **Scaled surprise on the growth-drift rule (G2).** At each first post-report session closing 2%+ up, compute SUE from reported EPS; tag SUE above 1 vs not (the threshold of 1 is my choice, not the page's). Hold as G2 (20 days or close under 50-day, stop 3 ATR). Supports: G2 (watch only). Why real: drift after surprises. Could fool us: few trades; findings already show growth numbers add little over any post-report rise; page's own Sharpe figures conflict. Source: 15369.
3. **Calendar tags: expiry week and pre-holiday.** Tag each dip signal whose entry falls in the week of the third Friday, or within 2 sessions before a market holiday. Compare average R. Supports: both dips. Why real: thin trading or option hedging flows. Could fool us: very few pre-holiday cases; turn-of-month already failed; neither page states any result. Sources: 15295, 15301.

## Most useful lesson
Test a filter as the same entries with and without it, over many random entry sets (19465), and flip the mapping as a sanity check (18155: the reversed version also beat SPY). A grid where every setting beats SPY is not proof (21382, 21469).
