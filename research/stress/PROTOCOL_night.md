# Night study (26 Dec 2026): four lessons from recent books and articles, written before any result
Trades: RSI2, DIP and STOCH with unchanged rules (run.py MID settings), 50 most traded US shares, today's companies only, Feb 2005 to 11 Mar 2026, costs included. Periods: P1 = signals to 2015, P2 = 2016 on.
A. FILTERS. Each splits the SAME baseline trades into kept and removed, using only what was known at the signal close.
- NEWS (Jegadeesh, Luo, Subrahmanyam, Titman): remove a signal when the company's report came in the 5 sessions up to and including the signal day. Report times: SEC 8-K file, only from the first year with reports for most of the shares.
- QUIET (Dai, Medhat, Novy-Marx, Rizova: lower turnover, longer-lasting reversal): keep a signal only when the day's volume is below its 50-day average.
- INDEX (Kullamagi): keep a signal only when the market line's 10-day average is above its 20-day average.
HELD UP = pooled kept minus removed average R above 0 in both periods; above 0 in at least 2 of 3 rules in both periods; and the pooled gap over all years beats 95% of 2,000 random splits that remove the same number of trades within each rule. Three filters are tried, so one 5% pass by luck has about a 14% chance.
B. WIDER STOP (Robot Wealth, SetupAlpha: a stop hurts dip buying). Stop at 2.5 (ours), 4, 6 and 10 ATR, all else the same. Shown two ways: average R (profit per dollar risked, what matters at a fixed 0.75% risk) and average % per trade at equal position size. HELD UP for us = average R of a wider stop above ours in both periods for at least 2 of 3 rules. A wider stop with a higher % but lower R is "true, but no use at fixed risk".
No second round on these ideas. A pass earns a silent paper comparison, not a change to the alerts.

## Addendum, written after A and B (none held up) and before C and D
C. LOUD. In A the opposite of QUIET did better (heavy-volume dips +0.146R, quiet +0.073R). That was seen in the results, so it proves nothing there. Fresh check on shares not used for it: ranks 51-200 and 201-500 by dollar volume, same three rules, same split (day's volume above its 50-day average = kept). HELD UP = gap above 0 in both periods in both lists AND beats 95% of random splits in both lists.
D. MIX (Alvarez: combine different kinds of strategies). Plain = the three stock rules, at most 5 open, 0.75% each. Mix = the same with at most 4 stock trades plus at most 1 metals trend trade (our live metals rule, gold/silver/platinum), 0.75% each. Same challenge as books.py: fresh start every 5 trading days, both FTMO steps within 504 trading days. BETTER = more passed and no more failed in both periods. The metals rule was picked on this same history, which flatters D.

## Second addendum, before E, F and the repair of D
D repair: the first run of D let the last day of one metals trade leak into the next trade's path (largest gap 1.98R). Each metals trade is now replayed alone. Terms unchanged; the first D output is void.
E. ALERT SET. The owner's limit was tested on RSI2, DIP and STOCH. The alerts he receives are RSI2, DIP, breakout, gap up and smooth leaders; STOCH is silent. Same challenge, 5 open, 0.75%, for: BEST3, ALERTS (those five), BEST3 without STOCH, ALL SIX. Question: does taking every alert do worse than the best three? WORSE = fewer passed and no fewer failed in both periods. Rules as chosen in round 2 (paper_r2.CFG). Growth after reports, metals and crypto alerts are left out.
F. WEAKER EDGE. BEST3, 5 open, 0.75%: take a fixed amount off every trade so the average edge is 100%, 75%, 50%, 25% and 0% of the backtest. Shows how much of the pass rate rests on the edge being real. Description only, nothing to pass.
Limits for all: each 10-year period holds only about five separate 24-month windows, so differences under roughly 10 points mean little.

## Third addendum, before G and H (E: best three 69/2 and 63/13 passed/failed; alert set 23/28 and 67/13)
G. SECOND WAY TO JUDGE E. Rolling starts reuse the same few windows. Here all 2005-2026 trades are cut into half-year blocks by entry date; a made-up 24 months is four blocks drawn at random with their trades' real daily paths, and the FTMO rules are run on it. Whole blocks are redrawn 200 times to get an 80% range. Same block draws for every set, so differences are paired. Sets: BEST3, ALERTS, BEST3 plus breakout, BEST3 plus gap up, BEST3 plus smooth leaders, STOCH alone. CONFIRMED = BEST3 passes more than ALERTS in at least 90% of the 200 redraws.
H. RESIDUAL (Blitz et al.; New York Fed staff report 513: a fall that is the share's own, not the market's, reverses more). Split of the baseline trades: kept = the share's 5-day return is below the market line's. Same judging as A. Fourth filter tried tonight.

## Results so far and fourth addendum, before I and J
G: best three passed 53% (80% range 37-68), failed 17%; alert set 40% (27-54), failed 17%; best three ahead in 86% of redraws, bar was 90%: NOT confirmed, leaning. H: did not hold up (P2 gap -0.004).
I. EXITS from the 2026 books, replayed on the real daily path of each baseline trade (close-based, costs included).
- LOSER5 (cut losers): close at the 5th day's close if the trade is losing then. RSI2 and STOCH only; DIP leaves on day 5 anyway.
- HALF4 (Kullamagi): if ahead at the 4th day's close, sell half; the rest is stopped at break-even from the next day, otherwise unchanged exit. RSI2, STOCH, DIP.
- HOLD40 and HOLD60 (stick with winners): STOCH only, longer time limit, its loss-of-strength exit unchanged.
BETTER = higher average R in both periods for every rule it applies to, and the paired gap (whole months redrawn 2,000 times) above 0 in 95% of redraws. Four tried.
J. ODDS TABLE, block method of G, best three, 5 open: risk 0.4 to 1.5% against an edge of 100, 75, 50 and 0% of the backtest. Description only. The owner chooses the risk.

## Results of I, J and fifth addendum, before K
I: none better (LOSER5, HALF4 worse everywhere; HOLD40 +, 75%; HOLD60 +, 85%, bar 95%). J in night5.py output.
K. PICKING WITHOUT HINDSIGHT (Carver, "True Backtesting", Nov 2026: dropping ideas after seeing the results inflates the record). Every stock rule we have code for, rejected ones included: RSI2, nine of the third search, eight QuantConnect rules, and round 2's F2, F7, F8 as set there (21). From 2010 on, each January pick 3 using only trades closed before that day (needs 60 past trades), hold them for the year. Two ways to pick: highest average R, and highest t value. Reported: average R of the picks; of our three (RSI2, DIP, STOCH) over the same years; of all rules. The difference between ours and the picks is the hindsight in our choice. Description only. The rules themselves were still invented with today's knowledge, and the shares are today's companies.

## Round 2 (02:42), before L
L. ENTRY TIME (Lou, Polk, Skouras 2019: momentum profits come overnight, not in the session). Market dip and pullback only; RSI-2 already uses a limit. Same signals, own slots as before, same stop distance, same exit rules, costs included.
- LATE: buy at the CLOSE of the entry day instead of its open. - LIMIT: buy only at 0.25 ATR under the signal close (or a lower open), that day only; no fill counts as 0R.
BETTER = average R per signal above the open entry in both periods for both rules, and above 0 in 95% of month redraws. Two tried. Also shown, description only: the same trades' average move overnight and in the session.

## Round 3 (03:42), before M and N
M. SIMILAR TRADES ("portfolio heat" guides; no test of it was found). Best three, 5 places, 0.75%, block method of G with the same draws.
- ALIKE: skip a buy when its daily returns over the past 60 days correlate above 0.6 with 2 or more open trades.
- NEW2: at most 2 new trades a day in total.
BETTER = fails less AND passes no less than the plain account in the main estimate, and fails less in at least 90% of the 200 paired redraws. Two tried.
N. SPREAD AND BAD DAYS, description only. Cost per side 0.02, 0.07 (ours), 0.12 and 0.20% of price: average R and odds. And with 5 places at 0.75%: the worst days at the daily low, and how often a day cost over 2, 3 and 5%.

## Round 4 (04:42), before O and P
O. PAUSE A LOSING STRATEGY ("equity curve trading"). Best three, 5 places, 0.75%, block method and draws of round 3. Each rule's signals keep running on paper without a place limit; only trades closed before the entry day count.
- PAUSE1: skip a rule's new trades while its last 20 paper trades average below 0R. - PAUSEALL: skip every new trade while the last 30 paper trades of all three average below 0R.
BETTER = fails less AND passes no less than plain in the main estimate, and fails less in at least 90% of 200 paired redraws. Two tried.
P. FADING, description only: average R of the three rules' unlimited trades per five years, the slope per ten years with an 80% range from month redraws, and whether R after 20 losing-average trades differs from the rest.

## Round 5 (05:42), before Q and R. A correction, so no pass mark
Q. FTMO's page (read 26 Dec 2026): the daily limit is the BALANCE at midnight minus 5% of the starting size. Open losses carried over count again each day, and open profit given back counts too. Our simulator measured from the day before's equity. Odds redone with the balance rule, best three, 5 places, edge 100/75/50/0%, risk 0.4 to 1%: old terms (5%, second target 5%) and new Swing terms (3%, second target 6%).
R. FUNDED, 12 months, balance rule: every 21 trading days with equity above 0, all trades close, 80% of the profit is paid and a new account starts. Shown: breached in 12 months, breached before any payout, average and median paid in % of account. Assumed, not read: the 21-day rhythm and 80% share.
S. (seen after Q: with a 3% daily limit, 5 x 0.75% = 3.75% of open risk breaks it.) Options table for the owner, description only: 2, 3, 4, 5 places x 0.5, 0.6, 0.75, 1, 1.25% under both sets of terms, edge 100 and 75%. No single best cell is to be called proven.

## Round 6 (06:42), before T and U
T. EARNINGS AHEAD (services advise getting out; no test found). Best three with their own slots, shares with 8 or more known reports, entries from 2009. Report day = first session that can trade on it; the date is assumed known 5 sessions before, which is not always so.
- EXIT: sell at the last close before a report that falls inside the trade. - SKIP: do not buy when a report falls in the next 5 sessions.
BETTER = average R per trade up (EXIT: change over all trades; SKIP: kept minus removed) in both periods, to and from 2016, and above 0 in 95% of month redraws. Two tried.
U. ROOM IN THE ACCOUNT, description only. Size of all open trades at 0.75% as % of the account; then the odds (5% daily, balance rule) when a buy that would take the total over 100% (stocks 1:1) or 300% (1:3) is left out. FTMO's own share leverage on Swing was not found; 1:1 and 1:3 are what review sites claim.

## Round 7 (07:42), before V
V. FRESH CHECK of the one lead from part I: the strong-stock pullback held up to 60 days instead of its normal limit, everything else unchanged, on shares ranked 51-200 and 201-500 by dollar volume. HELD UP = average R above the normal limit in both periods in both lists AND above 0 in 90% of month redraws in both lists. HOLD60 only, one try. HOLD40 is printed for information. Same calendar as part I, so not fully independent.

## Round 8 (08:43), before W
W. FTMO'S OWN SHARES, description only. All odds tonight used the 50 most traded US shares; the owner can only buy those FTMO lists. Odds redone with the balance rule on today's FTMO list (hindsight: the list holds companies that did well): best three and RSI-2 + dip only, 5 places, 0.5 / 0.6 / 0.75%, both sets of terms, edge 100 and 75%.
