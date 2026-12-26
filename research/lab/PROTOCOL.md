# Champions and the 4H/1H strategy: rules and pass marks
Written and committed before any result of these rules was seen (2026-12-20). Not to be loosened afterwards.

## What is and is not new evidence
- OANDA gold and forex 2005-2026, and US stocks 2011-2026, were already used for other rules in this project. These exact rules were never run. So history here can reject a rule, or justify paper trading. It cannot prove one.
- The champions' rules were published after the years that made them famous. Results before 2020 are the fairer test of them.

## Strategy S0: 4H trend + 1H pullback momentum
The owner's report names it but gives no exact rules. These are my rules. Gold, EURUSD, GBPUSD, USDJPY, buys and sells (sells = mirrored prices). Grid in brackets, BASE first.
- 4H trend up: EMA50 > EMA200 and close > EMA50 on the last finished 4H bar [or 20/50].
- 1H pullback: within the last 8 bars a low touched the 1H EMA20 [or EMA50].
- Momentum back: 1H close above EMA20 and above the highest high of the previous 3 bars [or 1], with RSI14 > 50 and rising [or no RSI condition].
- Buy the next 1H open. Stop 0.25 ATR14 under the 8-bar low; risk must be 0.5 to 6 ATR. One position per market and side.
- Exit 2R [or 3R, or a 3 ATR trail from the highest close]. At most 120 hours.
48 configurations.

## Champion rules, US stocks, daily bars (16 configurations each, BASE first)
My mechanical versions of what they describe. Their stock choice, news reading, intraday entries and adding to winners are not in them. A signal uses data to the close of day t; the order is for day t+1. Ranked by 3-month gain when too many signals come at once.
"Market on" = equal-weight line of liquid stocks has EMA9 > EMA21. ADR = 20-day mean of high/low - 1. DV = 20-day mean dollar volume. One position per stock.
1. **LUK pullback** (Martin Luk). DV >= $50M, ADR >= 5%, up 30% in 21 or 63 days, EMA 9>21>50, close above the VWAP anchored at the 250-day high [or no VWAP], all on day t-1; market on. Day t low touches the EMA9 of t-1 [or 5, 13, 21] but not more than 1 ADR below; close above it, above the open, and in the top 60% of the range. Stop = day t low, 2-5% away and at most half the ADR. Next open. Sell 15% at 3R; rest at the open after a close under EMA9 [or 21]; 15 days at most.
2. **LAW first dip** (J Law). DV >= $100M. Up 25% [or 15%] within 20 days into a 60-day high, with a day of 1.5x volume. First touch of the EMA20/SMA20 band within 15 days of that high; close not more than 2% under the band; mean volume since the high below the 50-day mean [or not required]; low within 5% of the old 60-day high before the move [or not required]. Buy-stop above day t high, good for 3 days. Stop 0.1 ATR under the lower of day t low and the band, 2-8% away. Sell 1/3 at 5R; rest after a close 1% under the 20 band [or EMA10].
3. **KULLAMAGI breakout**. DV >= $20M, ADR >= 5% [or 4%], up 25% in a month, 50% in 3 or 150% in 6. Last 10 [or 20] days: range at most 2.5 ADR [x1.4 for 20], later half's low above the first half's low, close above SMA10, 20 and 50. Buy-stop at the range high, next day only. Stop 1 ADR [or 0.5] under. Sell half after 4 days, stop to breakeven, rest after a close under SMA10 [or 20].
4. **EPISODIC PIVOT** (Kullamagi). Opens 10% [or 15%] above the last close, volume 3x the 50-day mean, day's dollar volume >= $50M, closes in the top half, not already up 40% in 3 months [or no limit]. Next open. Stop = low of the gap day [or 1 ADR], at most 12% away. Sell 1/3 after 4 days, stop to breakeven, rest after a close under SMA20 [or 10].
5. **VCP breakout** (Minervini, Ryan, Adhikary's share setups). Trend template (close>SMA50>150>200, SMA200 rising, 30% above the year low, within 25% of the year high), strength rank >= 0.8 [or 0.9], DV >= $20M. Last 10 days' range at most 0.6 [or 0.45] of the 30 days before, with below-average volume. Buy-stop at the 10-day high, next day only. Stop = 10-day low, at most 8% [or 5%]. Sell half at +20%; rest after a close under SMA50 [or 20].
6. **KELL wedge pop**. DV >= $50M, ADR >= 3% [or 5%], within 25% of the year high. A close under EMA10 or EMA20 in the last 5 days, then a close above both and above the previous 5-day [or 10-day] high, at most 20% above EMA10; market on [or no market filter]. Next open. Stop = low of those days, 2-8% away. Sell 1/3 when the close is 30% above EMA10; rest after a close under EMA20 [or 10].
7. **SHORT the bounce** (Luk, Law). Mirror image: DV >= $50M, ADR >= 4% [or 6%], down 20% in 21 or 63 days, EMA 9<21<50, high touches EMA21 [or 9] and closes back under it and under the open; market off [or no filter]. Stop = day's high, 2-8% away. Next open. Sell 15% at 3R; rest after a close above EMA9 [or 21]; 15 days at most.
Not testable here: Ty Rajnus (micro-cap dilution shorts; no data, not on FTMO), Adhikary's options, anything needing 1-minute stock prices.

## Costs
S0: `manual4.costs` (FTMO commission and swap, assumed spread), checked against real Dukascopy bid/ask. Stocks: 0.07% per side (0.004% FTMO commission, rest half-spread and slippage, assumed) plus the median FTMO overnight charge for stocks. Positive swap never counted.

## Pass marks for calling a rule "worth paper trading" (BASE configuration; all needed)
 1. Average R > 0 after costs with its 90% range (months resampled) above 0.
 2. Average R > 0 at double costs.
 3. Walk-forward, rolling AND anchored: average R > 0.
 4. Beats the null: S0 above 95% of day-shuffled markets; stocks above 95% of random-entry sets drawn from the same screened stocks.
 5. Probability of backtest overfitting (CSCV, 16 blocks) under 20% for the grid.
 6. Deflated Sharpe at least 95%, counting every configuration in this protocol (160).
 7. Hansen SPA p < 5% for the grid.
 8. At least 75% of the grid has average R > 0.
 9. Independent engines: trade-by-trade agreement explained, average R within 0.02R.
10. S0: second price feed also > 0.
Also reported, not a pass mark: trades a week (goal 2-4), regimes, crisis periods, combinatorial purged cross-validation paths, FTMO-listed stocks and coins only.
For "profitable" nothing here is enough: that needs the live paper record.

## The lab must prove itself first
On made-up data with no edge, it must not pass a grid more than about 5% of the time; with a planted edge, it must find it.

## Notes added after the audit (2026-12-20). Nothing above was changed
- Bug found after the first run: Luk's VWAP condition was switched off by a coding slip. Fixed; only results after the fix are reported. First-run number without the condition: +0.21R.
- Next-open entries: the stop distance limits in the rules are checked at the signal close. At the next open the trade is skipped if the real distance is outside 1-8% (Luk), 2-8% (Law, Kell), 1-12% (pivot, short). This was coded but not written above. Read strictly (2-5% at the real entry), Luk's rule takes 282 trades and one trade, VKTX +86R, makes most of the profit.
- Law's stop buffer is 0.1 of the daily range (ADR), not 0.1 ATR. Stock tests start in mid-2005, not 2011. At most 10 open trades and 5 new ones a day.
- The first random-entry comparison ignored those account limits and was too easy. It was replaced by one with the same limits.
- Mark 9 is judged by hand: S0 in four engines plus the auditor; Luk by the auditor and the published study; the other six rules have one engine only, so they cannot pass it.
