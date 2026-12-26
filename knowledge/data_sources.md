# Data sources (checked 2026-12-20)
- WORKS: Hugging Face stratos-org/ohlcv-750, Binance data-api.binance.vision, Stooq world zip (the owner downloads it; in Downloads).
- MISSING on this PC: falcon_peak_code.zip, notes.md, Stooq US file (d_us_txt.zip). Needed for the 2006-2026 stock test.
- BLOCKED (the owner's note, not retested): Yahoo, FRED, Dukascopy. Never spoof user agents.
- Python: use `~/.cache/falcon-venv/Scripts/python.exe`. A venv inside the project breaks pyarrow (Windows path too long), and plain `python` opens the Microsoft Store.
- WORKS: Hugging Face AYUSHKHAIRE/all-stock-market-data-daily-updates (labelled CC0, updated daily): US daily bars from 2010, split-adjusted, not dividend-adjusted. Covers 46 of FTMO's 60 equities. Daily ranges match ohlcv-750; the two may share an upstream source, so this is not an independent check.
  Traps: thin old listings (SW, FERG, AMCR) create fake -245R trades, and EXPE, GEN, KDP, WY have spin-off/special-dividend gaps. Both are handled in `falcon/data.py`. Delisted names such as SIVB and TWTR are missing.
- STILL MISSING: AIRF, SPCX, ANT.
- Stooq says its free data ends 1 Jan 2027. Its download asks for a typed code, which the owner must enter.
- WORKS (live metals and US indices): Binance public futures, fapi.binance.com/fapi/v1/klines, no key: XAUUSDT, XAGUSDT, XPTUSDT, QQQUSDT, SPYUSDT, IWMUSDT. `falcon/data.py` appends them after the Stooq file ends. Bars since Dec 2025-Jun 2026 only.
  Checked against Stooq over the overlap: daily return correlation 0.95+ (metals, US500, US2000), 0.91 (US100). Metals trend signals: 19 of 21 the same, none extra. US100 trend: 10 of 16 the same, 2 extra.
  Rehearsed with Stooq cut at 30 Nov 2026: closes stayed within 1.5% for 14 days. These are futures prices, not FTMO quotes.
- Stooq history is saved in `data/raw/stooq_world.parquet`, so the zip in Downloads is no longer essential.
- NO FEED YET: GER40, FRA40, HK50, JP225, N25, SPN35, UK100, AUS200, EU50. They go stale and the scan lists them as not scanned.
- WORKS for research, too late for daily alerts: Hugging Face Traders-Lab/TroveLedger (from Yahoo via yfinance, CC BY-NC-SA): 11 European FTMO stocks, dividend-adjusted, euros. LVMH bars in 2000 are broken, so the loader starts in 2001.
- CORRECTION: the AYUSHKHAIRE set is not reliably daily. It skipped 14-18 Dec 2026 and often saves about 20:15 UTC, before the US close, leaving half-finished bars. Good for history, not alone for alerts.
- Daily scan stocks (45): 36 from ohlcv-750, plus BABA, ZM, MSTR, GME, ARM, SNOW, ASML (AYUSHKHAIRE history, recent days from Binance futures) and RACE, AZN (only when their file is current). Any stock behind Apple's last bar is listed as not scanned.
  Futures check on 7 of these plus AAPL, NVDA, TSLA, last 1-4 days replaced: Kotegawa signals 227 of 236 matched with 10 false; RSI-2 10 of 12 with 2 false; trend 23 of 28 with 4 false (1-day case). Earnings after the close can land a day early (SNOW gap 18%, GME 14%).
- TTE: FTMO's long swap is 5.7% a year of the New York price in dollars, about 6.1% of it in euros, like the other euro stocks (5.8-6.2%); US stocks are 7.2-8.3%. So FTMO's TTE looks like the Paris share. Not scanned. The 46-stock test used the New York listing for it.
- OANDA hourly and daily bars (`python scripts/fetch_oanda.py`, public Hugging Face copies by `bunqi`, no licence stated: private research only). Forex 2005 to 2026-12-11, gold from 2006-04; hourly data before 2005 is too thin. Daily closes match Stooq (median gap 0.02-0.03%, return correlation 0.97-0.99). Volume is one broker's tick count.
- FTMO forex and gold commission and swaps: `knowledge/ftmo_fx.csv`, from ftmo.com/wp-json/ftmo/symbols on 2026-12-20. Forex commission $5 a lot, read as the round trip.
- FTMO costs for all 167 markets: `knowledge/ftmo_all.csv` (2026-12-20). OANDA daily bars for 60+ forex, index, metal and commodity markets: `python scripts/fetch_macro.py` (hourly download stopped part way; rerun to continue).

## Added 2026-12-20 for the test lab
- `data/cache/us_all.parquet`: 4,530 US stocks, daily, 2004 to 2026-03-11 (Hugging Face `vessel888/us-stocks-daily-all`, no licence or origin stated). Every stock in it was still trading in March 2026: failed and bought-out companies are missing, so results are flattered.
- `data/raw/second/histdata_*.parquet`: one-minute gold, EURUSD, GBPUSD, USDJPY to March 2025 (Hugging Face `elthariel/histdata_fx_1m`, from histdata.com). Its clock runs one hour late during US summer time; `research/lab/s0_run.py` corrects it.
- `data/raw/second/duka_XAUUSD_*.parquet`: real gold bid and ask ticks for five months (Hugging Face `Henrik404/dukascopy-ticks`). Prices are in thousandths of a dollar.
- Test engines: own loop, own arrays, Backtrader and backtesting.py in `~/.cache/falcon-lab-venv`; VectorBT in `~/.cache/falcon-vbt-venv` (needs Python 3.12). Not used: LEAN (needs Docker or a cloud account), Zipline (no build for this Python), MT5 tester (needs the owner's broker login).
- Earnings history: Hugging Face `ZipLime/earnings-calendar` (apache-2.0, from SEC filing times; growth from 2009, reports to Sep 2026, no analyst estimates) in `data/raw/earnings/`. Median price gap on its report days 2.5% against 0.5% on other days.
- Live report times and growth: data.sec.gov (free, no key, generic client name). Checked against the file above: 63 of 63 report days and 57 of 57 growth pairs the same. Growth arrives with the 10-Q/10-K, sometimes days after the press release. ASML, BABA and BRK-B are not covered. www.sec.gov refuses us (403).
- Earnings dates, forecasts and reported EPS: api.nasdaq.com/api/calendar/earnings (free, no key), `python scripts/fetch_calendar.py`, kept in `data/raw/nasdaq_earnings.parquet` from Nov 2022. Four years take about 20 minutes. No European home listings except Santander's US one. Future dates are often estimates.
- Refused or not allowed, 2026-12-20: marketscreener.com (403), www.nasdaq.com pages (time out), Google News feed (its robots file does not allow it). Not worked around.
