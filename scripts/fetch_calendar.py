"""Nasdaq's public earnings calendar for FTMO's shares: forecast and reported EPS, one request per weekday, kept in data/raw/nasdaq_earnings.parquet. Forecasts are as Nasdaq shows them today, not as first published.
  python scripts/fetch_calendar.py [first date] [last date]"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import sys, time, pathlib
import pandas as pd, requests
from falcon import data
OUT = pathlib.Path('data/raw/nasdaq_earnings.parquet')
def number(x):
    x = str(x or '').replace('$', '').replace(',', ''); s = -1 if x.startswith('(') else 1
    try: return s*float(x.strip('()'))
    except ValueError: return None
def day(d):
    r = requests.get(f'https://api.nasdaq.com/api/calendar/earnings?date={d}', headers={'User-Agent': 'research-client'}, timeout=20); r.raise_for_status(); return (r.json().get('data') or {}).get('rows') or []
def run(a, z):
    F = {r['symbol'] for r in data.ftmo() if r['class'] == 'Equities'}; old = pd.read_parquet(OUT) if OUT.exists() else pd.DataFrame(columns=['date']); rows, seen, bad = [], [], []
    for d in pd.bdate_range(a, z):
        for k in range(3):
            try: R = day(d.date()); break
            except (requests.RequestException, ValueError): R = None; time.sleep(2 + 4*k)
        if R is None: bad.append(str(d.date())); continue
        seen.append(d)
        for r in R:
            s = r['symbol'].replace('/', '.')
            if s in F: rows.append(dict(sym=s, date=d, time=(r.get('time') or '').replace('time-', ''), quarter=r.get('fiscalQuarterEnding'), forecast=number(r.get('epsForecast')), eps=number(r.get('eps')), last_eps=number(r.get('lastYearEPS')), last_date=r.get('lastYearRptDt')))
        time.sleep(.1)
    new = pd.DataFrame(rows); old = old[~old.date.isin(seen)]; T = pd.concat([old, new], ignore_index=True) if len(old) else new; T.sort_values(['date', 'sym']).to_parquet(OUT); return T, bad
if __name__ == '__main__':
    now = pd.Timestamp.now().normalize(); a = sys.argv[1] if len(sys.argv) > 1 else str(now.date()); z = sys.argv[2] if len(sys.argv) > 2 else str((now + pd.Timedelta(days=100)).date()); T, bad = run(a, z); print(len(T), 'rows', T.date.min().date(), T.date.max().date(), 'failed days', bad)
