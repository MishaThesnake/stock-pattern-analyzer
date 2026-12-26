"""Download long US daily history (2010 on) for the test universe. Usage: python scripts/fetch_long.py"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import io, pathlib, time, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from falcon import data
def get(t):
    for i in range(4):
        try:
            r = requests.get(f'{data.LONG}/{t[0]}/{t}.csv', timeout=60)
            if r.status_code == 404: return t, None
            r.raise_for_status(); d = pd.read_csv(io.BytesIO(r.content)); d['ticker'] = t; return t, d
        except Exception as e:
            err = e; time.sleep(5*(i + 1))
    return t, err
if __name__ == '__main__':
    d = pd.read_parquet(data.RAW/'ohlcv750.parquet', columns=['ticker']); u = d.ticker.unique()
    names = sorted({t for t in u if not any(c in t for c in '.^=')} | set(data.EXTRA))
    with ThreadPoolExecutor(8) as ex: R = list(ex.map(get, names))
    print('asked', len(names), 'missing', [t for t, x in R if x is None], 'errors', [(t, str(x)[:60]) for t, x in R if isinstance(x, Exception)])
    ok = pd.concat([x for _, x in R if isinstance(x, pd.DataFrame)]); ok.to_parquet(data.RAW/'long_us.parquet'); print(ok.ticker.nunique(), 'stocks', len(ok), 'rows')
