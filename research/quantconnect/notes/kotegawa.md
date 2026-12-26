# Kotegawa: QuantConnect notes (27 files: trend, carry, regime, Bitcoin as a signal)

"ns" = not stated on the page. Code-heavy files were partly read with code lines filtered.

| file | rule or lesson | period, universe | result on page | benchmark | costs / failed companies | usable |
|---|---|---|---|---|---|---|
| 10752 Goldman index replica | Video; reply says 50 unprofitable tech firms with top revenue | ns | ns | ns | ns | no: no rule or result |
| 15257 commodity trend | Monthly sign of (price - 5-month EMA) / vol, long/short | 2010-01 to 2020-01; 7 commodity futures | Sharpe -0.131 | SPY 0.805 | ns | no: failed |
| 15258 dual thrust | 4-day range; flip long/short at open +/- 0.5 x range (hourly) | 2004-2017; SPY, stocks | Sharpe -0.17, DD 41.1% (text also says it beat the market) | ns | ns | no: intraday, poor |
| 15264 FX carry | Monthly long highest-rate currency, short lowest | ns; 9 currencies | ns | ns | ns | no: needs rates |
| 15265 FX momentum | Long 3 strongest, short 3 weakest, 12 months | 2006-2018; 15 pairs | ns | ns | ns | no: no result |
| 15269 gold timing | Hold gold if S&P earnings yield > 2 x 10-year yield | ns; gold | ns | ns | ns | no: needs fundamentals |
| 15272 correlation-adjusted momentum | 12-month t-stat clipped +/-1, Yang-Zhang vol sizing, correlation factor, monthly | 2018-01 to 2019-09; commodity futures | Sharpe 0.198 (plain -0.746) | SPY 0.46 | ns | no: short, futures |
| 15305 FX skewness | Weekly long if price skew < -0.6, short if > 0.6 | about a decade; 4 majors | about -0.330% a year | ns | ns | no: lost |
| 15344 oil predicts stocks | Monthly regression of SPY on last month's oil return | 2010-2017; SPY | Sharpe 0.726, 9 trades | 0.735 | ns | no: page says link insignificant |
| 15359 momentum + term structure | Long high-roll winners, short low-roll losers, monthly | ns; 22 commodity futures | ns | ns | ns | no: needs curve |
| 15366 futures reversal | Weekly, volume/open-interest filter; long worst, short best | ns; 4 FX, 4 index futures | ns | ns | ns | no: needs open interest |
| 15373 dynamic breakout II | 20-60 day lookback by vol; Bollinger(2) + N-day high/low; exit at N-day mean | 6 years; EURUSD, GBPUSD | EURUSD 2.3%/yr, Sharpe 0.31, DD ~14%; GBPUSD negative, DD ~19% | ns | ns | no: breakouts rejected |
| 15261 VIX term structure | Short VIX future if daily roll > 0.10, long if < -0.10 | ns; VIX futures | ns | ns | ns | no: curve |
| 15731 gold contango | Buy far / sell near gold future after a below-average day | 3 years; gold futures | 6.875% total, Sharpe 0.178, DD 14.2% | IEF 3.941%, 0.090 | ns | no: calendar spread |
| 15875 fast trend (Carver 8) | EMA16-EMA64 over vol, x4.1, cap 20, vol-target size, 10% buffer | 2020-07 to 2023-07; ES, 10y note | Sharpe 0.294, 607 trades; position capped at 1: 0.129 | vol-sized buy-hold -0.335 | fees yes; spread ns | partly: weak |
| 15935 why gold | Monthly fit of log gold on 10y real yield; hold if fitted > price | from 2019-01; XAUUSD | Sharpe 2.4, 40 trades; page warns of gold bull market | ns (15-year correlation yield -0.91, inflation -0.14) | ns | no: needs yields, one bull run |
| 15937 buying bitcoin | $10 weekly, or only after a 52-week high in last 6 months | from 2017-01; BTC | ns | ns | ns | no |
| 15959 adjusted trend (Carver 12) | Six EMA pairs with reshaped forecasts | 2020-07 to 2023-07; ES, 10y | Sharpe 0.193 vs 0.294 simple, 909 trades | 15875 | fees yes | lesson only: more filters did worse |
| 15989 risk regimes (Carver 13) | Forecast x M, M = EWMA10(2 - 1.5 x vol percentile) | 2020-07 to 2023-07; futures | Sharpe 0.944 vs 0.749 | same without regime | ns | partly: M needs only daily prices |
| 16001 carry + trend (Carver 11) | EMA 16/64, 32/128, 64/256 (60%) + carry (40%) | 2020-07 to 2023-07; 10 futures incl. gold, silver | Sharpe 0.749 vs 0.294 trend-only (universe also differs); a commenter says 0.1 from 2015 (unverified) | ns | ns | no for carry |
| 16014 spot trend (Carver 14) | Trend on carry-stripped prices; 40/60 trend/carry | 2020-07 to 2023-07; 10 futures | Sharpe 0.608 vs 0.749 (page's weight text contradicts itself) | 16001 | ns | no: curve |
| 16041 trend/carry mix (Carver 16) | Trend weight 0.5 + last-year outperformance / (2 x risk target), clipped 0-1 | 2020-07 to 2023-07; futures | Sharpe 1.11 vs 0.828 (16001 page says 0.749) | fixed mix | commissions only | no: carry |
| 17843 yen carry | 40x long USDJPY + 40x T-bills | 2024-01 to 08 | Sharpe 16 most of 2024, then 60% drawdown in 4 weeks | ns | loan rate modelled roughly | no: warning |
| 17902 BTC leading indicator | SPY unless BTC < lower Bollinger (30 days of hourly bars, 2 sd) | ns; SPY (text also says two-year average: inconsistent) | Sharpe 0.622; 23/30 settings beat benchmark | S&P 0.5 | ns | partly |
| 18784 crypto portfolios | Monthly equal / inverse-vol / HRP, top 10 coins | 8 years; Coinbase | Sharpe 0.794 / 0.853 / 0.922; 0/25 HRP settings beat BTC | BTC 1.157 | ns | lesson: alts lagged BTC |
| 20262 LPPLS bubbles | Bubble fit on 100 days; short if crash within 30 days, else EMA50/200 | 5 years; 100 most liquid US shares | Sharpe 0.503, DD 51.7% | SPY 0.4 (DD 24.5%); EMA only 0.16 | ns | no: noisy |
| 21195 BTC gate on QQQ | Weekly: QQQ if BTC > SMA50 and 20-day return > 0, else SHY | 2014-01 to 2026-08; Bitfinex daily | Sharpe 0.838; grid median 0.812; 25/25 beat SPY, 23/25 beat QQQ | SPY 0.564, QQQ 0.682; DD ns | ns | partly: best candidate, needs control |

## Ideas, best first

### 1. Bitcoin risk gate on our share entries (21195; support 17902)
- Rule: at the signal-day US close, BTC > its 50-day SMA AND BTC 20-day return > 0 (same clock time each day). Split RSI-2 dip, market dip, DOWN3 and smooth-leader trades into gate-on / gate-off and compare average R. Controls: the same 50/20 rule on SPY and on QQQ. Report high-beta growth shares separately. Data from 2015.
- Adds to: all four. findings.md has a Bitcoin T50 pass on crypto trend; I saw no test of it on share trades there.
- Why it might be real: Bitcoin reacts to risk appetite and trades at weekends.
- How it could fool us: may only restate the market trend; our share years are used up, so a back test is hindsight (tag paper trades instead); dips may earn most when BTC is weak; a gate cuts trade count, against 3-4 a week; the page tests a QQQ/cash switch, not swing trades, costs ns.

### 2. Volatility-percentile risk scaling (15989)
- Rule: per symbol, vol = 32-day EWMA std of daily returns; V = vol / its long average (up to 10 years); Q = share of past V below today's; M = 10-day EWMA of (2 - 1.5Q). Risk = base x M / average M, so average risk is unchanged. Compare R, drawdown and FTMO pass/fail with flat risk.
- Adds to: sizing, mainly metals and crypto trend.
- Why it might be real: volatility clusters.
- How it could fool us: one 3-year futures window; dips may pay best in high volatility; M above 1 breaks grade sizing and daily limits unless capped. Adds no trades.

No other idea. FX, carry and breakout pages need rate or curve data, or show weak results in line with our rejections.
