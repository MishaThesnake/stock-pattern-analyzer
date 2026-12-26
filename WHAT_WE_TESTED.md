# What we tested, and what failed

Most popular swing-trading ideas we tried did not work. This page saves you from testing them again.

**R** is the amount risked on a trade: +0.10R means earning 10% of your risk on an average trade. Results are after assumed costs. Share tests mostly use companies that still exist today, which flatters them. "Failed" means failed under our rules and data, not that nobody can make it work.

## Popular ideas that failed
| Idea | Result | Details |
|---|---|---|
| Shorting shares at an all-time high | All 16 versions lost, -0.07R to -0.32R | `research/validation/ath_short.py` |
| Shorting a "selling zone" that turned price down several times | All 16 versions lost, -0.09R to -0.26R | `research/validation/zone_short.py` |
| Doing the opposite of a losing strategy | 50 tests, none usable. In 28, both directions lose, because costs are paid either way | `research/validation/opposite.py` |
| Buying before earnings because good results are expected | -0.45% on average, although 75% beat the forecast | `research/round3/expected_good.py` |
| 4-hour trend with a 1-hour pullback, gold and currencies | 0 of 48 versions made money | `research/lab/REPORT.md` |
| Trend pullback, breakout and retest, mean reversion, momentum pullback on gold and currencies | 0 of 16 pairs passed, from 1,422 settings | `reports/strategies/` |
| Published breakout and pullback rules of well-known traders, as we coded them | None passed | `research/lab/REPORT.md` |
| Pausing a strategy after a losing stretch | Made results worse | `knowledge/lessons.md` |
| Waiting for a slightly lower price than the open | Missed 39% of trades, often the best ones | `knowledge/lessons.md` |

## The 70% win rate trap
You can make almost any strategy win about 70% of the time by taking a small profit early. We sold two thirds of each trade at +0.3R, and **randomly chosen strong shares also won about 70%**. The same exit made our own trades earn less: +0.10R instead of +0.15R since 2016. Never judge a strategy by its win rate alone.

## What is still alive
None of these is proven. They are being paper tested with rules fixed beforehand.

| Strategy | Tested wins | Average | Main doubt |
|---|---|---|---|
| RSI-2 dip in strong shares | 67% | +0.08R | small edge, sensitive to costs |
| Market dip, buying the strongest shares | 57% | +0.09R | trades come in clusters |
| Strong-stock pullback | 48% | +0.12R | much weaker outside the 50 most traded shares |
| Smooth leaders | 51% | +0.13R | only +0.05R when failed companies were included |

The first two held up on QuantConnect's data, which includes companies that failed.

## Lessons worth stealing
1. Write down what counts as a pass **before** you run the test.
2. Compare with random entries in the same market. In a rising market, random buying makes money too.
3. Count every version you tried. The best of 40 coin flippers looks like a genius.
4. Thirty or sixty trades prove almost nothing: a strategy with no edge is above zero about half the time.
5. How much you risk changes your odds more than any filter we tried.
6. The spread is easy to ignore and can remove a small edge completely.

Every test with dates, numbers and corrections is in [knowledge/findings.md](knowledge/findings.md). Found a mistake? Please open an issue.
