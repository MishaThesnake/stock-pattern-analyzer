# Simons: QuantConnect notes

Key pages were read; long software, demo and ML pages were skimmed (searched for results and bias terms).

| file | rule / lesson | period, universe | page result | benchmark | costs, failed companies | usable |
|---|---|---|---|---|---|---|
| docs__v2__cloud-platform__backtesting__report | Report shows PSR, drawdown, rolling Sharpe/beta, crisis periods. | not stated | not stated | not stated | not stated | partly: crisis split for our rules |
| docs__v2__cloud-platform__backtesting__research-guide | Fix a hypothesis first; overfit gauges: backtests 30-70 possible, 70+ probable; parameters 10-20 possible, 20+ probable; hours 8-16 possible, 16+ probable. Optional recent-data holdout. | not stated | not stated | not stated | not stated | yes: count our tests; keep a holdout |
| docs__v2__cloud-platform__live-trading__reconciliation | Run out-of-sample backtest beside live; gaps come from data, fill modelling, market impact, brokerage, restarts. | not stated | not stated | not stated | market impact not modelled | yes: compare each live signal and fill |
| docs__v2__cloud-platform__live-trading__results | Live results page with out-of-sample backtest curve. | not stated | not stated | not stated | not stated | no: software |
| docs__v2__cloud-platform__optimization | Optimized values may fail out of sample. | not stated | not stated | not stated | not stated | partly: warning only |
| docs__v2__cloud-platform__optimization__getting-started | How to launch a grid optimization; same overfit warning. | not stated | not stated | not stated | not stated | no: software |
| docs__v2__cloud-platform__optimization__objectives | Objectives CAGR, drawdown, Sharpe, PSR (chance Sharpe beats a benchmark, allows skew/kurtosis). | not stated | not stated | not stated | not stated | partly: PSR as extra measure |
| docs__v2__cloud-platform__optimization__parameters | Cloud optimizer: at most 3 parameters; more raise overfit risk. | not stated | not stated | not stated | not stated | partly |
| docs__v2__cloud-platform__optimization__results | Parameter Stability: heatmap zones where neighbouring values give similar results. | not stated | not stated | not stated | not stated | yes: neighbour test |
| docs__v2__research-environment__applying-research__airline-buybacks | Logistic regression on airline close vs buyback price. | 2019-2021, airlines | 55.8% accuracy before costs | not stated | no costs | no: tiny sample |
| docs__v2__research-environment__applying-research__hidden-markov-models | HMM splits low/high volatility regimes. | from 2010, SPY | not stated (lower variance in low regime) | not stated | not stated | no: our filter is simpler |
| docs__v2__research-environment__applying-research__kalman-filters-and-stat-arb | Cointegration spread on FX pairs. | 2021, 5 USD pairs | not stated | not stated | not stated | no: in-sample demo |
| docs__v2__research-environment__applying-research__long-short-term-memory | LSTM price forecast, 80/20 split. | 2019-2021 | not stated | not stated | not stated | no: demo |
| docs__v2__research-environment__applying-research__mean-reversion | Demo: buy preselected stocks more than 1 std below 30-day mean. | 2021, hand-picked basket | not stated (theory figure about 85%, untested) | SPY set; result not stated | not stated | no: one year, chosen list, no test result |
| docs__v2__research-environment__applying-research__pca-and-pairs-trading | PCA then cointegrated pair. | 2021 | not stated | not stated | not stated | no: demo |
| docs__v2__research-environment__applying-research__random-forest-regression | Random forest on fractionally differenced prices. | 2019-2021 | not stated | not stated | not stated | no: demo |
| docs__v2__research-environment__applying-research__sparse-optimization | Track/beat QQQ with fewer names. | 2020 to Mar 2021 | not stated | QQQ; values not stated | not stated | no |
| docs__v2__research-environment__applying-research__uncorrelated-assets | Equal-weight 5 least correlated assets. | 2021 | not stated | 5 most correlated; values not stated | not stated | no |
| docs__v2__research-environment__meta-analysis__optimization-analysis | Load optimization results in research. | not stated | not stated | not stated | not stated | no: software |
| docs__v2__writing-algorithms__datasets__algoseek__us-equities | US equity price data description. | not stated | not stated | not stated | not stated | no: data reference (skimmed) |
| docs__v2__writing-algorithms__datasets__quantconnect__us-equity-security-master | US equity master, about 30,000, free of survivorship bias; splits, dividends, delistings, ticker changes. | from 1998 | not stated | not stated | delisted yes | yes: supports our QC check |
| docs__v2__writing-algorithms__key-concepts__research-guide | Walk-forward, paper test, test other markets. Look-ahead: report dates, adjusted prices, hindsight universes. Survivorship: point-in-time members. Short borrow limits. | cites Wang et al. 2014 | period-end dates can inflate earnings-yield factor by 60% (cited) | not stated | short borrow cost off by default | yes: checklist |
| docs__v2__writing-algorithms__live-trading__reconciliation | Same, plus: opening auction price can arrive late; live indicators mix pre and post split/dividend data. | not stated | not stated | not stated | market impact not modelled | yes: reconciliation causes |
| docs__v2__writing-algorithms__optimization__parameters | Overfit = many parameters or values sensitive to small changes. Optimize on old data, test on recent, or walk forward. | not stated | not stated | not stated | not stated | yes: neighbour test for DOWN3 |
| docs__v2__writing-algorithms__optimization__walk-forward-optimization | Re-fit parameters periodically on a trailing window; rarer re-fits reduce overfit. SPY EMA-cross example, monthly on 365 days. | SPY example | not stated | not stated | not stated | partly: we use fixed rules |
| docs__v2__writing-algorithms__reality-modeling__slippage__key-concepts | Slippage can be + or -; depends on delay, connection, volatility. | not stated | not stated | not stated | not stated | yes: hand trading adds delay |
| docs__v2__writing-algorithms__reality-modeling__slippage__supported-models | Default slippage is zero (NullSlippageModel); volume-share and market-impact models optional. | not stated | not stated | not stated | default zero | yes: our QC runs have none |
| docs__v2__writing-algorithms__reality-modeling__trade-fills__key-concepts | Fills full and immediate; no partial fills; daily-data orders wait for next bar. | not stated | not stated | not stated | not stated | yes: fill timing |
| docs__v2__writing-algorithms__reality-modeling__trade-fills__supported-models__equity-model | Market-on-open fills at bar open +/- slippage. Stop: min/max(open, stop) -/+ slippage. No fill on data not newer than the order. | not stated | not stated | not stated | slippage per model | yes: entry-day stop issue in falcon_check |
| docs__v2__writing-algorithms__reality-modeling__trade-fills__supported-models__latest-price-model | Fills at latest quote/trade/close +/- slippage. | not stated | not stated | not stated | not stated | no: not our model |
| docs__v2__writing-algorithms__securities__asset-classes__us-equity__corporate-actions | Adjusted mode folds splits/dividends into price; delistings send warning then delisted events. | not stated | not stated | not stated | not stated | partly: confirms our setting |
| docs__v2__writing-algorithms__universes__equity-cfd | CFD universe selection. | not stated | not stated | not stated | not stated | no: software (skimmed) |
| docs__v2__writing-algorithms__universes__equity__alternative-data-universes | Universes from alternative datasets. | not stated | not stated | not stated | not stated | no: software (skimmed) |
| docs__v2__writing-algorithms__universes__equity__fundamental-universes | Includes delisted names; financials as originally reported; reference and sector fields hold today's values on past dates. | about 8,100 tickers | not stated | not stated | delisted yes; ETFs, ADRs, OTC excluded | yes: ADRs absent from our QC top 50; avoid static sector fields |
| docs__v2__writing-algorithms__universes__equity__legacy-fundamental-universes | Older coarse/fine universe method. | not stated | not stated | not stated | not stated | no: software |
| docs__v2__writing-algorithms__universes__equity__liquidity-universes | Select by dollar volume. | not stated | not stated | not stated | not stated | partly: we already do |
| docs__v2__writing-algorithms__universes__equity__morningstar-migration | Morningstar data migration. | not stated | not stated | not stated | not stated | no: software (skimmed) |
| forum__list__1__research | Index of research post titles only. | not stated | not stated | not stated | not stated | no: titles, no results |
| forum__list__2__research | Index of research post titles only. | not stated | not stated | not stated | not stated | no: titles, no results |
| forum__list__3__research | Index of research post titles only. | not stated | not stated | not stated | not stated | no: titles, no results |
| forum__list__4__research | Index of research post titles only. | not stated | not stated | not stated | not stated | no: titles, no results |
| forum__list__5__research | Index of research post titles only. | not stated | not stated | not stated | not stated | no: titles, no results |
| forum__list__6__research | Index of research post titles only. | not stated | not stated | not stated | not stated | no: titles, no results |
| forum__list__7__research | Index of research post titles only. | not stated | not stated | not stated | not stated | no: titles, no results |
| research__15263__forecasting-stock-prices-using-a-temporal-cnn-model__ | Temporal CNN on 3 tech stocks. | not read; 10 runs | average Sharpe -0.274 | QQQ Sharpe 0.877 | not stated | no: failed; runs vary |
| research__15268__gaussian-naive-bayes-model__ | Naive Bayes on last 4 daily returns, 10 largest tech stocks, at the open. | 5 years | says higher Sharpe than SPY; no figures in text | SPY; figure not stated | not stated | no: tech only, no numbers |
| research__15270__gradient-boosting-model__ | Gradient boosting on technical indicators, SPY intraday. | 5 years | not stated in text (source paper claims Sharpe over 20) | not stated | not stated | no: intraday |
| research__15371__svm-wavelet-forecasting__ | SVM plus wavelet forecast. | not stated | Sharpe 0.553 | SPY Sharpe 0.463 | not stated | no: small margin, black box |
| research__15603__head-amp-shoulders-ta-pattern-detection__ | Short the 5 closest head-and-shoulders matches among top 500, time exit. | Jan 2022-Jun 2023 | Sharpe 0.55, 1,817 trades | SPY long -0.179, short 0.409 | not stated | no: 17 months, weak market |
| research__15923__three-common-implementation-mistakes__ | Fire once per signal; avoid extra variables and optimization. | not stated | not stated | not stated | not stated | partly: already do |
| research__15925__the-importance-of-benchmarking__ | Choose absolute or index benchmark before designing. | not stated | Sell in May: same return, lower volatility (no figures) | S&P 500 | not stated | partly: compare our rules to holding SPY |
| research__16977__greeks-and-iv-implementation__ | Option Greeks and IV checks. | not stated | not stated | not stated | not stated | no: options |
| research__18285__factor-optimization-framework-on-spy-constituents__ | Monthly factor weights fit on trailing return, large SPY names; optimized lookback and universe size. | Jan 2015 to post date | Sharpe 0.764; 74/120 and 89/96 settings beat buy-hold; no clear centre | SPY 0.547; equal 0.616; cap weight 0.675 | not stated | partly: report share of settings beating benchmark |

- docs__v2__cloud-platform__backtesting: software only
- docs__v2__cloud-platform__backtesting__getting-started: software only
- docs__v2__cloud-platform__backtesting__results: software only
- docs__v2__cloud-platform__optimization__strategies: software only
- docs__v2__research-environment__applying-research: software only
- docs__v2__research-environment__applying-research__key-concepts: software only
- docs__v2__research-environment__key-concepts__research-engine: software only
- docs__v2__writing-algorithms__historical-data__warm-up-periods: software only
- docs__v2__writing-algorithms__optimization: software only
- docs__v2__writing-algorithms__reality-modeling: software only
- docs__v2__writing-algorithms__reality-modeling__key-concepts: software only
- docs__v2__writing-algorithms__reality-modeling__slippage: software only
- docs__v2__writing-algorithms__reality-modeling__trade-fills: software only
- docs__v2__writing-algorithms__reality-modeling__trade-fills__supported-models: software only
- docs__v2__writing-algorithms__trading-and-orders__order-types: software only
- docs__v2__writing-algorithms__trading-and-orders__order-types__other-order-types: software only
- docs__v2__writing-algorithms__universes__equity: software only

## Audit of our tests

### Gaps
1. **falcon_check.py has no stop on the entry day** (lines 193-198). The stop is sent only after the entry fill, on daily bars, and the fill page says an order is not filled on data no newer than itself. So the first bar the stop can use is day 2. third_strategy.py lines 95-97 does stop on day 1, so the "independent check" follows a different rule. Effect: trades that hit the stop on day 1 stay alive; RSI-2 +0.103R and dip +0.103R could move (direction and size unknown until rerun). Check: in the QC order list count trades whose day-1 low <= fill - risk; or add that case and rerun. Read from the code and doc, not seen in an order list.
2. **DOWN3's pass is not shown to survive small changes or real fills.** One setting each (third_strategy.py lines 41-50; 3 closes, strength 0.7, 2.5 ATR, 10 days, 5-day average) with no neighbour test, and a margin of +0.008R at the strict lower bound. Our own late_entry.py shows a 0.25% worse entry takes it to 0.000R. QC: prefer flat zones of parameter values. Check: write the neighbour grid first (2/3/4 down days, strength 0.6/0.7/0.8, stop 2/2.5/3, hold 7/10/13), report every cell and the share positive; it may only demote DOWN3, never pick a new setting.
3. **The open-fill cost is assumed, never measured.** SIDE=0.0007 (third_strategy.py line 5, falcon_check.py line 12); no slippage model is set and LEAN's default is zero, so entry and stop fills are the exact official open/stop. findings.md says FTMO spreads are assumed. The owner fills a CFD by hand. Check: for each signal log FTMO bid/ask at the open and the owner's fill minus the official open, in % and R; rerun each rule with that added per side.
4. **DOWN3 is not in the live comparison.** forward.py's TESTED dict has no DOWN3, and paper_r2.py's families do not include it, so the new passing rule with the thinnest edge gets no live-vs-backtest record there. GAP is in (T3). Check: add DOWN3 to the paper test. Also fills() in forward.py compares entry prices only, not exits or stop slippage.
5. **The multiple-testing correction covers one run only.** third_strategy.py line 130 divides by 8; the project has tried far more rules on overlapping years (findings.md headings), and QC's gauge calls 70+ backtests probably overfit. The strict bound is less strict than it reads. Check: keep a running count of rules tried; treat DOWN3 as paper-test strength until forward trades agree.
6. **DOWN3 and GAP never ran through LEAN's own order engine.** falcon_check.py line 13 has only smooth, dip, rsi2. Our simulator was matched to our engine on DIP, BRK, GAP (findings), not DOWN3. Check: add DOWN3 to falcon_check after fixing gap 1.

Minor: random control is only 20 runs (line 109), so "beats 90%" is coarse; 200 is cheap. QC data after 11 Mar 2026 (line 151) is not used by these scripts; running it is a sanity check only (too few trades to prove a +0.05R edge).

### Already right
- Survivorship: point-in-time top 50 from a universe that includes delisted names (third_strategy.py 161-182, 208, 222); a vanished series is closed at its last close (68-71).
- No look-ahead found in the simulator: signal at close t-1, fill at open t (86-94); stop at the worse of open and stop (78, 96); no reuse of a slot closed after the open (75-77, 87-90).
- Price > $5 and dollar volume use f.price / f.dollar_volume, not adjusted prices; rules use ratios.
- Former members kept so trades can finish; broken histories start a new series rather than bridge a hole (196-197).
- Rules and pass marks written before the run; no tuning; three separate periods, one unseen; month-block bootstrap; random-entry control.
- forward.py already compares paper results with the backtest and the owner's real entries with the tracker's.
- Walk-forward re-fitting is not needed for fixed, untuned rules.

## Ideas (tests of our rules, not new strategies)
1. DOWN3 neighbour grid as above. Supports or blocks three down days. Real if most neighbours stay positive; fools us if we then pick the best cell. Source: optimization results (Parameter Stability), parameters pages.
2. Fill-cost log at the open for every paper signal (fill minus official open, per trade, in R). All rules. Fools us with a short, calm sample. Source: slippage and reconciliation pages.
3. Re-run falcon_check with the entry-day stop. RSI-2 and market dip. Source: equity fill model page.
4. New strategy from these pages: none.
