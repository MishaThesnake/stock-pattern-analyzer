"""Downloads OANDA bars for every forex, index, metal and commodity market that FTMO also lists. Daily first, then hourly. Skips files already saved. Usage: python scripts/fetch_macro.py"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import io
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from fetch_oanda import get
from falcon.data import RAW
SKIP = ('HKD', 'SGD', 'TRY', 'THB', 'CN50', 'CHINA', 'SG30', 'USB', 'YB', 'XAUXAG', 'BTC', 'ETH', 'LTC', 'BCH', 'CHFZAR', 'ZARJPY', 'GBPZAR', 'JP225YJPY')
def one(a):
    repo, sym, tf, files = a; out = RAW/f'oanda_{sym}_{tf}.parquet'
    if out.exists(): return
    d = pd.concat([pd.read_parquet(io.BytesIO(get(f'https://huggingface.co/datasets/{repo}/resolve/main/{f}').content)) for f in files]); tmp = out.with_suffix('.tmp'); d.to_parquet(tmp); tmp.replace(out); print(sym, tf, len(d), pd.to_datetime(d.time.min(), unit='s').date(), flush=True)
if __name__ == '__main__':
    R = [x['id'] for x in get('https://huggingface.co/api/datasets?author=bunqi&limit=500').json()]; J = []
    for r in R:
        sym = r.split('_')[1]
        if any(k in sym for k in SKIP) and sym != 'HK33HKD': continue
        f = [x['rfilename'] for x in get(f'https://huggingface.co/api/datasets/{r}').json()['siblings']]; J += [(r, sym, tf, sorted(x for x in f if x.startswith(tf + '/') and x.endswith('.parquet'))) for tf in ('D', '60')]
    J = [j for j in J if j[3]]; J.sort(key=lambda j: j[2] == '60'); print(len(J), 'files to build', flush=True)
    with ThreadPoolExecutor(6) as ex: list(ex.map(one, J))
    print('ALL DONE', flush=True)
