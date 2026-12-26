"""Download the 11 European FTMO stocks and their US listings into data/raw/eu. Usage: python scripts/fetch_eu.py"""
import sys; sys.path.insert(0, '.')          # run from the project folder
import requests
from falcon import data
HOME = 'https://huggingface.co/datasets/Traders-Lab/TroveLedger/resolve/main/Stock'
if __name__ == '__main__':
    out = data.RAW/'eu'; out.mkdir(parents=True, exist_ok=True)
    for s, (t, a) in data.EU.items():
        jobs = [(f'{HOME}/{t}/{t}.days.valid.parquet', f'{t}.parquet')] + ([(f'{data.LONG}/{a[0]}/{a}.csv', f'adr_{a}.csv')] if a else [])
        for url, name in jobs: r = requests.get(url, timeout=90); r.raise_for_status(); (out/name).write_bytes(r.content)
    print({s: str(d.index[-1].date()) for s, d in data.eu_stocks().items()})
