# Inventory of every strategy the owner taught (2026-12-21)
Sources: the first brief (20 Dec), the Velotrade link, the four-strategy manual, the multi-engine mission, and "learn all of these people's skills" (the champions).
Marks: [T] = stated by the owner or his source. [A] = my assumption, because the rule was missing or could be read several ways. Signals use a finished bar; market orders fill at the next open.

## A. The first brief
| # | Strategy | Mechanical rule | Missing or ambiguous |
|---|---|---|---|
| A1 | RSI-2 dip (Connors) | [T] Close > 50-day > 200-day, top 20% relative strength, RSI(2) < 10. Buy limit at close - 0.5 ATR, stop 2.5 ATR, out on a close above the 5-day average or after 10 days | [A] ATR = 14-day average; strength = 40% 3-month + 20% each of 6, 9, 12 months; limit good for one day; stop measured from the fill |
| A2 | Minervini trend + breakout | [T] Trend template, 20-day-high breakout, stop at most 8% or 2 ATR, breakeven at +2R, sell half at +3R, rest out on a close under the 50-day (10-day once above +6R) | [A] Template = close > 50 > 150 > 200-day, 200-day rising for a month, 30% above the year low (stocks, coins), within 25% of the year high, strength rank 0.7+ (stocks). 50-day exit only starts after the half sale |
| A3 | Kotegawa dip | [T] Buy 10% below the 25-day average | [A] No exit or stop was given: stop 2.5 ATR, out on a close above the 25-day average or after 20 days |
| A4 | Qullamaggie breakout, daily | [T] name and "fails on daily data" only | [A] All of it: strong month/quarter, tight 10-day range, buy-stop at the range high, stop 1 daily range, half off after 4 days, rest under the 10-day. His real entry is intraday: not testable here |
| A5 | Episodic pivot | [T] "gap-up" only | [A] Gap 10%+ on 3x volume, stop at the day's low, a third off after 4 days, rest under the 20-day |
| A6 | Parabolic short | [T] name only | [A] Up 50%+ in 10 days with 3 up closes in a row, then the first close under the previous low: short, stop at the 3-day high, cover on a close under the 10-day average or after 10 days |
| A7 | Bitcoin RSI, 5m to 4h | [T] "loses money after costs" | [A] Buy when RSI(14) crosses back above 30, sell short when it crosses back below 70, out at the opposite signal, RSI 50 or 100 bars, stop 3 ATR |

## B. Velotrade page (all [T] from the page, numbers [A] where the page gives a range; code `falcon/velotrade.py`)
| # | Strategy | Rule |
|---|---|---|
| B1 | Moving-average pullback | Rising 20 EMA, above the 50-day, higher high; dip to the EMA in the last 5 bars, close above the previous high. Stop under the dip, target the old high or 2R |
| B2 | Breakout and retest | Close above a 40-day base (up to 8 ATR high), retest within 15 days with a rejection candle. Target = height of the base |
| B3 | Range bounce | Flat 60-day range touched twice on both sides, rejection at the floor. Half off in the middle, rest at the top |
| B4 | Fibonacci pullback | Leg of 6+ ATR, dip to 38-62%, rejection. Stop at 78.6%, target the old high |
| B5 | RSI divergence | Lower low in price, higher low in RSI(14) from under 35, close above the swing between them. Target 2R |
| B6 | Bull flag | Pole of 5+ ATR in 10 days, 5-15 quiet days holding half of it, close above the flag line. Target = pole, at most 2R |

## C. The owner's manual (XAUUSD, EURUSD, GBPUSD, USDJPY, long and short, 4-hour and daily; code `falcon/fx.py`)
The manual lists choices to test, not one fixed rule. The plainest reading is the "original" below; every other choice it names is in the grid.
| # | Strategy | Original [A: plainest reading] | Grid |
|---|---|---|---|
| C1 | Trend-following pullback | Daily and weekly trend, any pullback, break of the minor swing, stop 0.25 ATR beyond the pullback, 2R, 4-hour chart | areas, confirmations, entries A/B/C, 7 exits |
| C2 | Breakout and retest | Tight 30-bar range, close beyond it, retest plus candle, daily trend, 2R, 4-hour | break type, retest or not, range size, 6 exits |
| C3 | Mean reversion | Outside 2 standard deviations, close back inside, any regime, out at the mean, 4-hour | 4 stretch measures, 3 regimes, 4 entries, 4 exits |
| C4 | Momentum pullback | 4 ATR impulse, any 15-62% pullback, directional candle, 2R, 4-hour | 2 impulses, 3 depths, 4 entries, 6 exits |

## D. The multi-engine mission
D1. 4H trend + 1H pullback momentum. [T] name only. [A] rules in `research/lab/PROTOCOL.md`. Gold and three pairs, long and short.

## E. The champions (US stocks; [A] daily-bar versions, `research/lab/PROTOCOL.md`)
E1 Martin Luk pullback, E2 J Law first dip, E3 VCP breakout (Minervini, Ryan, Adhikary), E4 Oliver Kell wedge pop, E5 shorting the bounce (Luk, Law). Kullamagi's two are A4 and A5.
Not testable: Ty Rajnus (tiny-company shorts), Adhikary's options, anything on 1-minute stock prices.

That is 23 strategies.

## Rules that sit on top, not strategies
| Rule from the owner | Where it is tested |
|---|---|
| Breakeven at +2R / after TP1; three take-profits | modified versions M3, M4; `reports/round2_breakeven.csv`, `round2_tp3.csv` |
| Market trend filter | M1; `reports/market_trend.csv` |
| No new challenge while gold and Bitcoin are both under their 200-day average | account rule, shown in the scan |
| A share expected to report well is worth a try | `reports/expected_good.csv`: no edge found |
| At most 8 open, 0.5% risk for FTMO | account test |

## Built by the team from the above: MODIFIED versions, kept apart
F1 market dip (from A1), F3 breakout (A2), F4 gap up (A5), F8 smooth leaders (A2's strength idea), G2 growth after earnings (A5), gold momentum pullback (C4). Rules: `research/round2/`, `research/round3/`, `paper_gold.py`.

## Added after the independent review (2026-12-21)
B1's full rule, as coded (these numbers were only in the code): green candle closing above the previous high; no close in the last 5 bars more than 1 ATR under the 20 EMA; stop 0.1 ATR under the dip; the old high is the target if it is at least 0.5 ATR away, never beyond 2R; first signal day only; out after 30 days. Without this small print it makes +0.06R on metals instead of +0.12R.
