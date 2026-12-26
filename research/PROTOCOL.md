# Team search: 2 to 4 trades a week, profitable (the owner, 2026-12-20)
Written and committed before any result was seen. It cannot be loosened afterwards.

## Goal
One rule set (it may trade many FTMO markets) giving 2 to 4 new trades a week on average, with a tested edge after costs.

## Periods
- Build on data before the hold-out only. Hold-out: stocks, forex, indices, metals, commodities 2019-01-01 to the end; crypto 2022-07-01 to the end.
- Each desk may try up to 60 configurations on the build period, and logs EVERY one. Then it names ONE final rule and runs it on the hold-out ONCE. A second look at the hold-out is not allowed, whatever it shows.

## Pass marks on the hold-out, all needed
1. 2 to 4 new trades a week on average (104 to 208 a year), and no calendar year under 60.
2. Average R after costs above 0, with its 90% range (months resampled, `stocks17y.ci`) above 0.
3. Average R above 0 at double costs.
4. Average R above 0 in both halves of the hold-out.
5. Beats random entries with the same markets, side, stop size and exit.
A result that misses only number 2 may be reported as "promising, unproven". It is not a pass.

## Costs and fills
- Commission and swap per side from `knowledge/ftmo_all.csv` (swap points x 10^-digits per unit per night; crypto swap is % a year). Never count a positive swap as income. Use today's price to turn points into % of price.
- Spread (full, assumed): stocks 0.10%, crypto 0.10%, major forex 0.012%, other forex 0.025%, exotics 0.08%, big indices 0.02%, small indices 0.04%, gold 0.03%, other metals 0.06%, oil 0.05%, gas and crops 0.15%.
- Signal on a completed bar, fill at the next open. Stop before target in the same bar. Gaps fill at the open. Every trade has a hard stop; R is the distance to it.

## Traps already hit in this project
- Hindsight lists: FTMO's stocks and coins are today's survivors. Crypto must use the top coins by volume at each past date (`pit_crypto.py`). A stock rule must also hold on the wider US list (`stocks17y.py`).
- Beating zero is not enough in a rising market: compare with random entries.
- Overlapping trades are not independent: use the range, not the trade count.
- Finished work: read `knowledge/findings.md`. Do not re-run what already failed.

## Conduct
- Write only inside your own folder `research/<desk>/`. Do not edit any other file, commit, send messages, read `.env`, or touch `data/journal.db`, `data/monitor*` or the live scripts: the monitor runs from this folder every 15 minutes.
- At most 3 worker processes. No package installs. No invented data.
- Python: `~/.cache/falcon-venv/Scripts/python.exe -W ignore`, with `PYTHONIOENCODING=utf-8`. Run from the project root. Use the Write tool for long scripts.
- Deliver `research/<desk>/rule.py` (one final rule, runnable), `configs.csv` (every configuration tried on the build period), `trades.csv` (hold-out trades: sym, side, entry_date, exit_date, entry, stop, exit, R, cost) and `report.md` (one page).
