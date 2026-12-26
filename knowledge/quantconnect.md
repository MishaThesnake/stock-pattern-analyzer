# What we learned from QuantConnect and from AI fund teams (25 Dec 2026)
Team notes with page links: research/quantconnect/notes/. Our tests: findings.md. A published result is the author's claim, not our result.

## What was read
- 193 pages of research posts, lessons and docs, by five members; Munger attacked the test plan. The 82 "strategy library" doc pages are dead links.
- 463 of about 510 strategies on quantconnect.com/strategies (names and headline numbers; the last pages did not load), about 30 full descriptions; 11,041 forum titles, 289 threads downloaded, about 25 read.

## Lessons kept
- Their leaderboard ranks on 3 months of results. The top one had +18% in 3 months, but lost 1.6% a year over 5 years with a 57% drawdown. Never copy from the ranking.
- Trust a setting only when its neighbours work too.
- A stop must be able to trigger on the day of entry. Our first QuantConnect test missed that; fixed, RSI-2 barely changed.
- Judge a filter on the same entries with and without it. Compare live fills with the backtest: fill cost is our biggest known risk.
- Authors there retired systems too: hourly breakouts lost 20-30% of the edge to financing (697); a pullback with too many conditions gave 2 trades in 3 years (695); 12-month momentum over 27 years: Sharpe 0.089, drawdown 80.5% (forum 20419).

## Not tested, and why
- Earnings drift and after-earnings dips (396, 254, 224): need earnings dates and EPS; the dip one has no fixed exit.
- Hourly gold and commodity breakouts (571, 239, 739, 610): need hourly data; 610 gives no rules on its page.
- Fibonacci and "smart money" (546, 716): the pages do not give exact rules.
- ETF rotation, leveraged funds, volatility products, options: not our instruments or not swing trades.

## AI fund teams
- MarketSenseAI (https://arxiv.org/html/2604.17327): news, fundamentals, price and macro agents plus one that decides. Live signals, S&P 500, 19 months: strong buys +2.18% a month against +1.15% equal weight (p 0.003). On the S&P 100 not significant (p 0.166). No bear market, no full costs.
- DeepFund (https://arxiv.org/html/2505.11065v2): live, 17 Mar to 17 Apr 2025: one of the AI models made money (+1.1%); others lost up to about 6%.
- Look-Ahead-Bench (https://arxiv.org/pdf/2601.13770): AI backtests fade badly on data the model has not seen.
- Man Group (https://www.man.com/insights/what-ai-can-do-for-alpha): one AI has the idea, one codes it, one judges it; same bar as for people; people sign off. No performance figures.
- Industry overview (https://www.tommasomariaricci.com/blog/ai-for-hedge-funds, a blog, second-hand): AI funds' edge about 0.5% a month before 2017, not distinguishable from zero since.
- Common to them: specialists plus one decision, live tests, comparison with random or passive, risk rules outside the AI, a person who signs off. We do these; we are weakest on live results and on fundamentals data.

Result (25 Dec 2026): of the 8 rules tested, 1 earned a paper test (STOCH, strong-stock pullback, +0.096R) and 7 were rejected. Numbers in findings.md.
