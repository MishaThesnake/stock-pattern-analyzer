# Falcon Peak

**Is your trading strategy skill or luck?** Check it in one command, and see which popular swing-trading ideas failed when we tested them.

> Research and education, not financial advice. Nothing here is proven in live trading, and nothing here places a trade.

## Start here: check your own trades
Works with trades from any strategy, market or platform. You need [Python](https://www.python.org/downloads/) and two packages, no account or key.

Download the project with **Code > Download ZIP**, unzip it, open a terminal in that folder and run:
```
pip install pandas numpy
python check_trades.py examples/market_dip_trades.csv
```
Here is part of the answer:
```
PROMISING, NOT PROVEN. Paper trade it with the rules fixed before you rely on it.

Win rate          54%. It means little without the next line
Average           +0.069R a trade. Likely true value: +0.005R to +0.134R (90% range)
Luck              a strategy with no edge does this well 3.9% of the time

  Risk   Pass   Fail  Running   with a quarter less edge
  0.5%    41%    17%      43%   33% pass, 21% fail
    1%    51%    47%       2%   46% pass, 53% fail
    2%    34%    66%       0%   31% pass, 69% fail
```
The table estimates your odds of passing a two-step prop firm challenge at each risk level.

**For your own trades,** make a CSV file with one row per closed trade:
```
date,R
2026-01-05,1.8
2026-01-09,-1
```
`R` is the profit divided by the amount you risked. You can give `profit` and `risk` in money instead. Then run `python check_trades.py my_trades.csv`.

| Option | Use |
|---|---|
| `--tried 40` | you tried 40 versions and kept the best. Be honest: this changes everything |
| `--risk 0.5 1 2` | risk levels to compare, in % |
| `--target 10 5 --daily 5 --total 10` | your prop firm's rules, in % |

**See how luck fools people:** `examples/lucky_coin_trades.csv` is the best of 40 coin flippers. Alone it looks promising, with 63% wins. Add `--tried 40` and it is exposed.

## See what failed before you try it
**[What we tested, and what failed](WHAT_WE_TESTED.md)**: shorting highs, selling zones, the 70% win rate trap, and what is still alive.

## Other good tools
We are not the first to do this. We downloaded these and compared the first three with ours on 26 December 2026.

| Tool | Use it for |
|---|---|
| [Prop Firm Sim](https://github.com/LuxAlgo/prop-firm-sim) | exact firm rules, fees and payouts. For trades held for days that win and lose in groups, it was more optimistic than ours: 61% against 51% passing at 1% risk on the example file |
| [skill-backtest-overfit](https://github.com/quantskills/skill-backtest-overfit) | the strictest correction when you tried many versions |
| [Trading Model Analysis Suite](https://github.com/OmidVHeravi/Trading-Model-Analysis-Suite) | many extra statistics for trades that do not depend on each other |
| [martex-quant](https://github.com/martex-dev/martex-quant) | the same kind of honest research for crypto, with a long list of failed ideas |

How often each luck check wrongly approved strategies with **no edge** (5% is ideal, 600 tries each):

| Check | Trades that move together | Separate trades | Best of 40 tried |
|---|---|---|---|
| `check_trades.py` | 6% | 3% | 2% |
| skill-backtest-overfit | 8% | 4% | 0% |
| Trading Model Analysis Suite, t-test | 18% | 4% | 4% |

We designed this comparison, and its first column suits our method. Run it yourself: `research/stress/tools_compare.py`. An earlier version of our own check failed the last column with 33%, and this comparison is how we found out.

## The rest of the project
Falcon Peak also scans US shares, metals and crypto on FTMO's list, sends alerts and paper tests its strategies.

### What it does
- **Scans** daily prices and grades setups A+ to F from their tested record.
- **Alerts** to Telegram with the entry, stop, reasons and risk, checked every 15 minutes while the PC is on.
- **Paper tests** each strategy with rules fixed before the first trade, so the results can be trusted.
- **Tests ideas** with costs, random comparisons and pass marks written down before each run.

## Folders
| Folder | Contents |
|---|---|
| main folder | `check_trades.py` and the live programs: scanner, monitor, paper tests, trade tracking |
| `examples/` | trade lists to try |
| `falcon/` | shared code: data, indicators, risk, grades, messages |
| `knowledge/` | findings, lessons and data sources. **Start with `lessons.md`** |
| `research/` | every study, with its rules written first. `research/early/` holds the first one-off tests |
| `reports/` | results and daily scans |
| `scripts/` | data downloaders |
| `tests/` | automatic checks |
| `quantconnect/`, `pine/`, `mt5/` | QuantConnect, TradingView and MT5 versions |
| `.claude/agents/` | the eight research team members |

Price data, the trade database and keys are not in this repository (`.gitignore`).

## Set up the scanner and alerts (Windows)
```powershell
python -m venv $env:USERPROFILE\.cache\falcon-venv
& $env:USERPROFILE\.cache\falcon-venv\Scripts\python.exe -m pip install -r requirements.txt
```
**The scanner needs one file you download by hand:** the daily ASCII "World" file, `d_world_txt.zip`, from [Stooq](https://stooq.com/db/h/), saved in your Downloads folder. Stooq has said its free data ends on 1 January 2027, so get it before then. `check_trades.py` does not need it. The first `python scan.py` also downloads share prices and takes a few minutes.

Some research scripts also need `numba` and `scipy`. Run everything from the main folder.

## Daily use
| Command | What it does |
|---|---|
| `python scan.py` | daily scan and graded list |
| `python rank.py crypto` (or `metal`, `stock`) | ranks every market |
| `python monitor.py status` | shows if the alerts are really running |
| `python forward.py` | paper results against the backtest |
| `python weekly.py` | weekly review |
| `python my_trades.py`, `python positions.py` | trades reported as open |
| `python -m pytest` | runs the checks |

`install_monitor.ps1` sets up the 15-minute alerts and `telegram_setup.py` connects Telegram. The key stays in `.env`.

After changing strategies or replacing price files, delete `data/cache/*.pkl` and rerun the research scripts.

## Rules of the project
1. No automatic trading.
2. No invented prices, news or data. "No trade today" is a valid answer.
3. Pass marks are written before a test is run, and failures are reported.
4. Every win rate is shown with its average result and a random comparison.
5. Risk per trade and the most trades open at once are settings the owner chooses (`falcon/risk.py`).
6. Keys and passwords never go into the code.

## Licence
[MIT](LICENSE): use, change and share it, and keep the copyright notice.
