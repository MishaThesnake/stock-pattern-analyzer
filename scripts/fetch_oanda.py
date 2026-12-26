"""Downloads OANDA hourly and daily bars (public Hugging Face copies by 'bunqi', no licence stated) to data/raw/oanda_<SYM>_<60|D>.parquet.
Usage: python scripts/fetch_oanda.py [SYM ...]"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import io, sys, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests
from falcon.data import RAW
NAME = {'XAUUSD': 'Gold', 'XAGUSD': 'Silver', 'XPTUSD': 'Platinum', 'XCUUSD': 'Copper'}; S = requests.Session()
def get(u):
    for w in (2, 8, 20, 45, 0):
        try:
            r = S.get(u, timeout=60)
            if r.status_code == 200: return r
            err = r.status_code; w = max(w, int(r.headers.get('retry-after', 0) or 0)) if r.status_code == 429 else w
        except requests.RequestException as e: err = type(e).__name__
        time.sleep(w)
    raise RuntimeError(f'{err} {u}')
def fetch(sym):
    repo = f'bunqi/OANDA_{sym}_{NAME.get(sym, sym)}'; files = [x['rfilename'] for x in get(f'https://huggingface.co/api/datasets/{repo}').json()['siblings']]
    for tf in ('60', 'D'):
        want = sorted(f for f in files if f.startswith(tf + '/') and f.endswith('.parquet'))
        with ThreadPoolExecutor(6) as ex: d = pd.concat(ex.map(lambda f: pd.read_parquet(io.BytesIO(get(f'https://huggingface.co/datasets/{repo}/resolve/main/{f}').content)), want))
        d.to_parquet(RAW/f'oanda_{sym}_{tf}.parquet'); print(sym, tf, len(want), 'files', len(d), 'rows', flush=True)
    return d
if __name__ == '__main__':
    for s in sys.argv[1:] or ['XAUUSD', 'EURUSD', 'GBPUSD', 'USDJPY']: d = fetch(s)
    print(d.head(3).to_string()); print(d.dtypes)
