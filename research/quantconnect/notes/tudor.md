# Tudor Jones notes: volatility, risk limits, drawdown, luck vs skill (36 of 36 files read)
"ns" = not stated on the page. "C/F" = costs included / failed companies included.

| file | rule or lesson | period, universe | page result | benchmark | C/F | usable |
|---|---|---|---|---|---|---|
| docs portfolio-margin-plots | Software reference: chart of margin used per holding | - | ns | ns | ns/ns | no: software |
| docs risk-management supported-models | Ready-made limits: per-position drawdown (default 5%), portfolio drawdown from start or peak (5%), trailing stop, take-profit, sector cap (20%). Portfolio model liquidates, then resets | - | ns (no test) | ns | ns/ns | partly: ideas for limits; its reset means it is not a permanent halt |
| docs buying-power | Software reference: leverage and margin checks (US stock default 2x) | - | ns | ns | ns/ns | no: software |
| docs margin-calls | Software reference: margin call warning at 5% margin left | - | ns | ns | ns/ns | no: software |
| docs margin-interest-rate | Title only | - | ns | ns | ns/ns | no |
| docs margin-interest key-concepts | Software reference; default brokerage model charges no margin interest | - | ns | ns | ns/ns | partly: check our QC runs add holding costs |
| docs margin-interest supported-models | Software reference: interest/funding models | - | ns | ns | ns/ns | no |
| 15297 paired-switching | Each quarter hold whichever of two negatively correlated assets did better last quarter | ns, two assets | ns | ns | ns/ns | no: not swing, no result |
| 15338 asset-class-momentum | Monthly hold top 3 of 5 asset ETFs by 12-month momentum | ns, 5 ETFs | ns | ns | ns/ns | no: 12m momentum already rejected |
| 15339 asset-class-trend-following | Hold each of 5 ETFs only above its 10-month average, else cash | ns, 5 ETFs | ns | ns | ns/ns | no: monthly, no result |
| 15341 beta country indexes | Monthly long low-beta, short high-beta quarter (1-year beta to SPY) | ns, 35 country ETFs | ns | ns | ns/ns | no |
| 15342 beta factors in stocks | Monthly long 5 lowest-beta, short 5 highest-beta stocks | ns, NYSE+Nasdaq | ns | ns | ns/ns (data source noted discontinued) | no: shorts, small names |
| 15351 leveraged ETFs + 200-day | Hold 2x S&P ETF above its 200-day average, else short Treasuries | 5 years (dates ns), SSO/SHY | Sharpe 0.555; drawdown ns | SPY 0.524 | ns/ns | no: tiny gap, slow |
| 15356 momentum/reversal + volatility | Among highest-volatility fifth, long 6-month winners, short losers; 6 overlapping tranches | ns, US stocks >$5, top half by size | ns | ns | ns/ns | no |
| 15380 VIX predicts index returns | Long index if VIX above 90th percentile of past 2 years; short if below 10th (text and code describe it slightly differently) | 2006-Aug 2018, OEF | ns | ns | ns/ns | partly: long side testable; no result given |
| 15381 volatility effect in stocks | Monthly hold 5 lowest 1-year-volatility of 50 largest liquid stocks | ns, US large | ns | ns | ns/ns | no: monthly, no result |
| 15382 volatility risk premium | Sell monthly straddle, buy 15% OTM put | ns, GOOG options | ns | ns | ns/ns | no: options |
| 15924 RSI + martingale | RSI<30 long, >70 short, double and reverse after losses; lesson: eventual catastrophic loss | 15 years, asset ns | beats SPY return, Sharpe 0.4, drawdown ns | S&P Sharpe 1.1 | ns/ns | partly: never add size after losses |
| 15928 Sortino alpha weighting | Monthly weight strategies to maximise trailing Sortino, walk-forward, no weight cap | ns, marketplace alphas | ns | ns | ns/ns | no |
| 15929 tranche rebalancing 60/40 | Move 1/12 of the way to target monthly instead of fully | from 2003, SPY/SHY | Sharpe 0.615 vs 0.595 full; drawdown 32.3% vs 35.1% | the full-rebalance run | fees shown, costs otherwise ns / n/a | no |
| 15933 tail-risk hedge | 99% SPY + 1% in far OTM puts | from 2007, SPY | max drawdown 48% vs 54% unhedged; Sharpe "slightly higher" | SPY 54% drawdown | ns/n/a | no: options |
| 15938 yield shock | Leave S&P while 10y yield > 90-day mean + 2.5 sd | from 1970, S&P | Sharpe 0.604, CAGR 8.558%, 229 trades, drawdown ns | 0.536, 7.593% | ns/n/a | partly: possible filter, small gain, one threshold |
| 17112 probabilistic Sharpe | PSR = chance the true Sharpe beats a chosen benchmark, using sample length n, skew, kurtosis (normal = 3): Z((SR-SR*)*sqrt(n-1)/sqrt(1-skew*SR+(kurt-1)/4*SR^2)), SR not annualised | examples; SPY last year | example SR 0.458: 0.989 if normal, 0.934 with fat left tail; 0.07 vs 0.05 gives 0.765 | SPY | n/a | yes: grade our rules |
| 17871 wheel | Sell 5% OTM puts, then covered calls | ns, SPY | Sharpe 1.083; drawdown ns; a commenter reports a 2010 margin call | SPY 0.7 | ns/n/a | no: options |
| 17879 leveraged ETF risk parity | Weekly equal-risk weights from 1-year covariance, includes long and short VIX ETFs | ns, leveraged ETFs | ns | ns | ns/ns | no |
| 17882 VIX z-score straddles | Short straddle when VIX high against its own average, long when low | ns, SPX options | "profitable", negative Sharpe | ns | ns/n/a | no: options |
| 18049 new 60/40 | Monthly decision tree on VIX, yield spread, rate; weights to assets predicted up; BTC capped 10% | Jan 2017-Sep 2024, SPY GLD BND BTC | Sharpe 0.794; drawdown ns; 32/49 variants beat SPY | SPY 0.564 | ns/n/a | no: monthly, leveraged 1.5x, ML |
| 18469 low beta by industry | Monthly low-beta stocks, equal weight per industry group | 2010-present, US liquid | Sharpe 0.669, beta 0.79; 19/30 variants beat | SPY 0.624 | ns (commenter warns fees)/ns | partly: equal industry weight as a limit; edge tiny |
| 18766 IV rank put writing | Sell far OTM SPX puts unless IV rank and strike count both high | 2016-present, SPX | CAGR 6.961%, ~93% expire OTM, drawdown ns; large occasional losses | none | ns/n/a | no: options |
| 20371 vol-targeted QQQ/TLT (CNN-LSTM) | QQQ weight = target vol / forecast vol (0 to 1), rest TLT | 2007-present, QQQ TLT | Sharpe 0.644; lagged QQQ in net profit; drawdown ns | QQQ 0.591 | ns/n/a | partly: inverse-vol idea only; gain small, mixed by crisis |
| 20886 MAX effect + VIX leverage | Monthly lowest-MAX decile (max 25); leverage 1.5x at VIX<=15 sliding to 1.0x at >=30 | 1998-Jun 2026, US >$5, >$1bn | Sharpe 0.57; 0.474-0.585 over 25 settings; drawdown ns; VIX overlay not tested on/off | SPY 0.335 | ns/ns | partly: overlay shape only, its own effect unmeasured |
| 21050 ETF momentum + correlation hedge | Short leg only when 20-day avg pairwise correlation > 250-day | Jul 2007-Jun 2026, 13 ETFs | Sharpe 0.498 (0.451 without hedge); drawdown ns | SPY 0.407 | ns/n/a | partly: correlation regime as a limit on related trades; hedge gain rests on few episodes |
| 21132 sales growth sizing | Monthly S&P weight 0-150% from sales-growth forecast / variance | Jul 2021-Jul 2026, SPY/BIL | Sharpe 0.753; drawdown ns; page warns unstable, possibly lucky timing | SPY 0.412 | ns/ns | no: 5 years, monthly |
| 21143 dual VIX premium | Short VIXY when VIX > 10-day realised vol and VIX<VIX3M; size VIX/100; idle cash in SPY. Comment: much of return is the SPY overlay | Jan 2016-Jul 2026 | Sharpe 0.729; drawdown ns | SPY 0.582 | ns (rebalance band for costs)/n/a | no: VIX products not in our account |

## Ideas, best first (none chosen for size; no page here proves a swing edge)

1. **Luck check with PSR** (17112). Rule: for each paper rule take weekly account returns after costs, compute PSR(0) and PSR(same-period S&P weekly Sharpe); report both, pass mark set before (options: 90%, 95%, 99%). Supports: grading all rules, smooth leaders first. Why real: corrects for short samples, skew, fat tails. Fool us: page's PSR does not correct for the many strategies we tried; clustered/overlapping trades are not independent, so use weekly returns, not trades; survivor bias passes straight through.

2. **Limit on related open trades** (risk-management supported-models; 18469; 21050). Rule: replay RSI-2, market dip, three-down with at most N open trades per sector (options N = 1, 2, 3, no cap) and report mean R, worst day, worst drawdown, FTMO pass/fail at 5% daily / 10% total. Second version: no new trade if 60-day return correlation with an open one > 0.7 (our threshold, not from a page). Supports: all dips, which arrive in clusters. Why real: several dips on one day are largely one market bet. Fool us: caps drop the best rebound days; many settings, one will look good by chance. No page tests it.

3. **VIX spike as support for market dip** (15380). Rule: VIX close above its 90th percentile of the prior 504 days -> buy US500 next open, hold 5 days; separately split market-dip trades by whether this was true. Compare with random days under the same trend filter. Why real: fear premium after selloffs (page's argument). Fool us: few independent episodes (2008, 2020), probably the same days as our dip, falls can continue into the 10% limit. Page gives no result.

4. **Volatility-scaled risk** (20886, 20371). Rule: on dip trades, bucket by VIX at signal close (<=15, 15-30, >=30): mean R, spread, worst day per bucket. Then, as options only, compare flat risk with a multiplier that only lowers risk (1.0 down to 0.67 as VIX goes 15 to 30, the page's 1.5-to-1.0 ratio). Why real: volatility clusters. Fool us: our ATR stops already shrink position size when volatility rises, so this may count it twice; dips may earn most when VIX is high; neither page isolates the overlay's effect.

## Drawdown control
No page tests a drawdown stop. The built-in portfolio drawdown model resets after liquidating, so alone it does not protect a 10% total limit. Martingale (15924): never raise size after losses.
