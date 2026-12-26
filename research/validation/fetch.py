"""Bitcoin 5-minute bars (Binance public data) and US central bank decision days (federalreserve.gov). Usage: python research/validation/fetch.py"""
import re, sys, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests
def btc():
    a, z = int(pd.Timestamp('2017-08-17').timestamp()*1000), int(pd.Timestamp('2026-12-20').timestamp()*1000); step = 1000*300000
    def one(s):
        for w in (1, 5, 20):
            try:
                r = requests.get('https://data-api.binance.vision/api/v3/klines', params=dict(symbol='BTCUSDT', interval='5m', startTime=s, endTime=min(s + step, z) - 1, limit=1000), timeout=30); r.raise_for_status(); return r.json()
            except requests.RequestException: time.sleep(w)
        raise RuntimeError(s)
    with ThreadPoolExecutor(6) as ex: K = [k for x in ex.map(one, range(a, z, step)) for k in x]
    d = pd.DataFrame([[k[0], *map(float, k[1:6])] for k in K], columns=['t', 'open', 'high', 'low', 'close', 'volume']).drop_duplicates('t').set_index('t').sort_index(); d.index = pd.to_datetime(d.index, unit='ms'); d.to_parquet('data/raw/btc_5m.parquet'); print('btc', len(d), d.index[0], d.index[-1])
MON = {m: i + 1 for i, m in enumerate('January February March April May June July August September October November December'.split())}
def month(s): return next(v for k, v in MON.items() if k.startswith(s.strip().split('/')[-1][:3]))
def fomc():
    out = []
    for y in range(2005, 2021):
        r = requests.get(f'https://www.federalreserve.gov/monetarypolicy/fomchistorical{y}.htm', headers={'User-Agent': 'research-client'}, timeout=30); r.raise_for_status(); time.sleep(.3)
        for m, d in re.findall(r'<h5[^>]*>\s*([A-Z][A-Za-z/]+)\s+([\d\-, –]+?)\s*(?:\([^)]*\)\s*)?Meeting', r.text): out.append((y, m, d))
    t = requests.get('https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm', headers={'User-Agent': 'research-client'}, timeout=30).text
    for y, block in re.findall(r'(20\d\d) FOMC Meetings(.*?)(?=20\d\d FOMC Meetings|$)', t, re.S):
        for m, d in re.findall(r'fomc-meeting__month[^>]*><strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<', block, re.S): out.append((int(y), m, d)) if 'notation' not in d and int(y) > 2020 else None
    R = []
    for y, m, d in out:
        n = re.findall(r'\d+', d)
        if n: R.append(pd.Timestamp(y, month(m), int(n[-1])))
    s = pd.Series(sorted(set(R))); s = s[s < '2026-12-20']; s.to_frame('date').to_csv('data/raw/fomc.csv', index=False); print('fomc', len(s), s.dt.year.value_counts().sort_index().to_dict())
if __name__ == '__main__': fomc(); btc()
