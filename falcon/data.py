"""Price loaders. Every loader returns daily bars (open, high, low, close, volume) and only COMPLETED days."""
import csv, io, pathlib, time, zipfile
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW, CACHE = ROOT/'data/raw', ROOT/'data/cache'
for _d in (RAW, CACHE): _d.mkdir(parents=True, exist_ok=True)          # a fresh copy has no data folder
STOOQ = pathlib.Path.home()/'Downloads/d_world_txt.zip'
SAVED = RAW/'stooq_world.parquet'
HF = 'https://huggingface.co/datasets/stratos-org/ohlcv-750/resolve/main/data/ohlcv.parquet'
LONG = 'https://huggingface.co/datasets/AYUSHKHAIRE/all-stock-market-data-daily-updates/resolve/main'
# FTMO stocks with a US listing that the ohlcv-750 set lacks, for research. TTE is a proxy: FTMO's swap fits the Paris share in euros.
EXTRA = ('BABA', 'RACE', 'ZM', 'MSTR', 'GME', 'ARM', 'SNOW', 'ASML', 'AZN', 'TTE')
COLS = ['open', 'high', 'low', 'close', 'volume']

# Scanned daily. True = Binance futures supply the latest days; RACE and AZN rely on their own file being current.
SCAN_EXTRA = {'BABA': True, 'ZM': True, 'MSTR': True, 'GME': True, 'ARM': True, 'SNOW': True, 'ASML': True, 'RACE': False, 'AZN': False}

METALS = {'XAUUSD': 'xauusd', 'XAGUSD': 'xagusd', 'XPTUSD': 'xptusd'}
# Cash-index or Stooq CFD proxies for FTMO's index CFDs. Not FTMO's own prices.
INDICES = {'US100': '^ndx', 'GER40': '^dax', 'FRA40': '^cac', 'HK50': '^hsi', 'JP225': '^nkx', 'N25': '^aex',
           'SPN35': '^ibex', 'US500': '^uslc', 'UK100': '^uklc', 'AUS200': '^aulc', 'US2000': '^ussc', 'EU50': '^eulc'}
# Public, key-less daily bars that continue the Stooq series. The other index CFDs have no tested feed.
LIVE = {'XAUUSD': 'XAUUSDT', 'XAGUSD': 'XAGUSDT', 'XPTUSD': 'XPTUSDT', 'US100': 'QQQUSDT', 'US500': 'SPYUSDT', 'US2000': 'IWMUSDT'}
CRYPTO_ALIAS = {'AVA': 'AVAX', 'LNK': 'LINK', 'NER': 'NEAR', 'ALG': 'ALGO', 'AAV': 'AAVE', 'BAR': 'HBAR', 'GAL': 'GALA',
                'MAN': 'MANA', 'VEC': 'VET', 'SAN': 'SAND'}

NICE = {'GE': 'GE Aerospace', 'GM': 'General Motors', 'AMZN': 'Amazon', 'GOOG': 'Alphabet', 'MSTR': 'Strategy', 'RTX': 'RTX', 'ZM': 'Zoom', 'BA': 'Boeing', 'ARM': 'Arm', 'SNOW': 'Snowflake', 'AZN': 'AstraZeneca', 'IBM': 'IBM', 'INTC': 'Intel', 'BRK-B': 'Berkshire Hathaway', 'XAUUSD': 'Gold', 'XAGUSD': 'Silver', 'XPTUSD': 'Platinum', 'XPDUSD': 'Palladium'}
def company(sym):
    """Readable name of an FTMO market."""
    return NICE.get(sym) or next((r['name'].split(',')[0] for r in ftmo() if r['symbol'].replace('.', '-') == sym), sym)

def ftmo():
    with open(ROOT/'knowledge/ftmo_symbols.csv', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def clean(d):
    d = d[~d.index.duplicated(keep='last')].sort_index()
    d = d[(d[COLS[:4]] > 0).all(axis=1)]
    d['high'] = d[COLS[:4]].max(axis=1); d['low'] = d[COLS[:4]].min(axis=1)
    return d[COLS].astype(float)

def fetch(url, timeout=30, waits=(3, 10, 25), budget=120):
    """GET that tries again after a dropped connection, a timeout or a server error. A refusal (4xx, 429 included) is never repeated.
    No new try starts after `budget` seconds, so a monitor pass stays inside its 12-minute limit."""
    t0 = time.monotonic()
    for wait in (*waits, None):
        try:
            r = requests.get(url, timeout=timeout)
            if r.status_code < 500 or wait is None: r.raise_for_status(); return r
        except requests.HTTPError: raise
        except requests.RequestException:
            if wait is None or time.monotonic() - t0 + wait > budget: raise
        else:
            if time.monotonic() - t0 + wait > budget: r.raise_for_status()
        time.sleep(wait)

def refresh_stocks():
    r = fetch(HF, 240)
    tmp = RAW/'ohlcv750.tmp'; tmp.write_bytes(r.content); pd.read_parquet(tmp); tmp.replace(RAW/'ohlcv750.parquet')

def stocks(now=None):
    """S&P 500 members in the dataset (survivor-biased). A US bar counts as complete from 17:00 New York time."""
    d = pd.read_parquet(RAW/'ohlcv750.parquet'); d = d[~d.ticker.str.contains(r'[.^=]')]
    d['date'] = pd.to_datetime(d.date)
    ny = (now or pd.Timestamp.now('UTC')).tz_convert('America/New_York')
    last = ny.normalize().tz_localize(None) - pd.Timedelta(days=0 if ny.hour >= 17 else 1)
    d = d[d.date <= last]
    out = {t: clean(g.set_index('date')[COLS].copy()) for t, g in d.groupby('ticker')}
    # A one-day jump this large is almost always an unadjusted split or spin-off in this dataset: drop the stock.
    jump = lambda x: (x.open/x.close.shift() - 1)
    return {t: x for t, x in out.items() if not ((jump(x) < -.45) | (jump(x) > .6)).any()}

def stooq(start='2004-01-01'):
    """Metals and index history from the Stooq world file. A copy is kept, because Stooq ends its free data on 1 Jan 2027."""
    if not STOOQ.exists() and not SAVED.exists(): raise FileNotFoundError(f'Metals and index history is missing. Download the daily ASCII "World" file d_world_txt.zip from https://stooq.com/db/h/ and save it as {STOOQ}')
    if not STOOQ.exists(): d = pd.read_parquet(SAVED); return {s: g[COLS].copy() for s, g in d.groupby('sym')}
    out = {}
    with zipfile.ZipFile(STOOQ) as z:
        names = {pathlib.PurePosixPath(n).stem: n for n in z.namelist() if n.endswith('.txt')}
        for sym, s in {**METALS, **INDICES}.items():
            d = pd.read_csv(io.BytesIO(z.read(names[s]))); d.columns = [c.strip('<>').lower() for c in d]
            d.index = pd.to_datetime(d.date.astype(str)); d = d.rename(columns={'vol': 'volume'})
            out[sym] = clean(d.loc[start:, COLS].copy())
    if not SAVED.exists() or SAVED.stat().st_mtime < STOOQ.stat().st_mtime: pd.concat([d.assign(sym=s) for s, d in out.items()]).to_parquet(SAVED)
    return out

def splice(old, new):
    """Append weekday bars after `old` ends, scaled to its price level by the last 5 shared closes."""
    new = new[new.index.dayofweek < 5]; r = (old.close/new.close).dropna().iloc[-5:]; add = new[new.index > old.index[-1]].copy()
    if len(r) < 5 or add.empty: return old
    add[COLS[:4]] *= r.median(); return pd.concat([old, add])

def futures(pair, refresh=True):
    """Completed UTC-day bars from Binance's public futures API, cached. Returns (bars or None, download ok)."""
    f = CACHE/f'fut_{pair}.csv'; ok = True
    if refresh:
        try:
            r = requests.get('https://fapi.binance.com/fapi/v1/klines', timeout=30, params=dict(symbol=pair, interval='1d', limit=1500)); r.raise_for_status()
            k = [x for x in r.json() if x[6] < time.time()*1000]                     # drop the unfinished day
            d = clean(pd.DataFrame([[float(v) for v in x[1:6]] for x in k], columns=COLS, index=pd.to_datetime([x[0] for x in k], unit='ms')))
            if f.exists(): d = clean(pd.concat([pd.read_csv(f, index_col=0, parse_dates=True), d]))
            d.to_csv(f)
        except requests.RequestException: ok = False
    d = pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else None
    if not ok and pair == LIVE['XAUUSD'] and d is not None:          # gold has a backup; its bars are used now but never saved among the contract's own
        from falcon import gold
        b = gold.days(d); today = pd.Timestamp.now('UTC').tz_localize(None).normalize()
        if b is not None: d = pd.concat([d, b[(b.index > d.index[-1]) & (b.index < today)]]); ok = True
    return d, ok

def extend(world, refresh=True):
    """Carry the Stooq series forward with Binance futures bars. Returns (series, symbols whose download failed)."""
    out, failed = dict(world), []
    for s, pair in LIVE.items():
        d, ok = futures(pair, refresh)
        if not ok: failed.append(s)
        if d is not None: out[s] = splice(world[s], d)
    return out, failed

def complete(d, saved_at):
    """Drop bars whose US session (17:00 New York) had not ended when the source file was saved."""
    return d[(d.index + pd.Timedelta(hours=17)).tz_localize('America/New_York') <= saved_at]

def extra_stocks(calendar, refresh=True):
    """US-listed FTMO stocks that ohlcv-750 lacks. The source skips days and often saves mid-session, so half-finished bars are
    dropped and recent US trading days (`calendar`) come from Binance futures where listed. Returns (stocks, failed, dropped)."""
    out, failed, dropped = {}, [], []; meta = CACHE/'extra_saved_at.txt'
    if refresh:
        try:
            r = fetch(LONG.replace('/datasets/', '/api/datasets/').replace('/resolve/main', ''), 60); at = r.json()['lastModified']; new = {}
            for t in SCAN_EXTRA: new[t] = fetch(f'{LONG}/{t[0]}/{t}.csv', 60).content
            for t, c in new.items(): (CACHE/f'extra_{t}.csv').write_bytes(c)
            meta.write_text(at)
        except requests.RequestException: failed += list(SCAN_EXTRA)
    if not meta.exists(): return out, failed, dropped
    for t, fut in SCAN_EXTRA.items():
        d = pd.read_csv(CACHE/f'extra_{t}.csv'); d.index = pd.to_datetime(d.timestamp, unit='s', utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
        d = complete(clean(d[COLS].copy()), pd.Timestamp(meta.read_text())); d = d[d.index <= calendar[-1]]
        if fut:
            x, ok = futures(t+'USDT', refresh)
            if not ok and t not in failed: failed.append(t)
            if x is not None: d = splice(d, x[x.index.isin(calendar)])
        g = (d.open/d.close.shift() - 1).iloc[-260:]
        if ((g < -.45) | (g > .6)).any(): dropped.append(t)          # same unadjusted-split guard as stocks()
        else: out[t] = d
    return out, failed, dropped

def _binance(pair):
    f = CACHE/f'{pair}.csv'
    old = pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else None
    start = int((old.index[-1].timestamp() if old is not None and len(old) else 1483228800)*1000); rows = []
    while True:
        r = requests.get('https://data-api.binance.vision/api/v3/klines', timeout=30,
                         params=dict(symbol=pair, interval='1d', limit=1000, startTime=start))
        if r.status_code == 400: return None           # pair not listed
        r.raise_for_status(); k = r.json(); rows += k
        if len(k) < 1000: break
        start = k[-1][0] + 1; time.sleep(.1)
    rows = [k for k in rows if k[6] < time.time()*1000]  # drop the unfinished day
    d = pd.DataFrame([[float(x) for x in k[1:6]] for k in rows], columns=COLS,
                     index=pd.to_datetime([k[0] for k in rows], unit='ms'))
    d = clean(pd.concat([old, d]) if old is not None else d); d.to_csv(f); return d

def crypto(refresh=True, failed=None):
    """A dropped connection is retried twice, then the saved prices are used and the symbol is added to `failed`."""
    syms = [r['symbol'] for r in ftmo() if r['class'] == 'Crypto']
    pair = {s: CRYPTO_ALIAS.get(s[:-3], s[:-3]) + 'USDT' for s in syms}
    def get(s):
        f = CACHE/f'{pair[s]}.csv'
        if refresh or not f.exists():
            for wait in (2, 5, 0):
                try: return _binance(pair[s])
                except requests.RequestException: time.sleep(wait)
            if failed is not None: failed.append(s)
        return pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else None
    with ThreadPoolExecutor(4) as ex: res = dict(zip(syms, ex.map(get, syms)))
    return {s: d for s, d in res.items() if d is not None and len(d) > 260}

def ftmo_stocks(all_stocks):
    """FTMO symbol -> dataset ticker, US listings only."""
    m = {r['symbol']: r['symbol'].replace('.', '-') for r in ftmo() if r['class'] == 'Equities'}
    return {s: t for s, t in m.items() if t in all_stocks and s != 'SAN'}

# Spin-offs and special dividends that look like crashes (EXPE/TripAdvisor, GEN, KDP, WY): use only the bars from that day on.
# Every other jump of 35%+ was listed and looks like a real move, so it stays: dropping real crashes would flatter the test.
CUT = {'EXPE': '2011-12-21', 'GEN': '2020-02-03', 'KDP': '2018-07-10', 'WY': '2010-07-20'}

# FTMO symbol -> (home listing, US listing of the same company). BMW's US listing is not in the dataset.
EU = {'ADSGn': ('ADS.DE', 'ADDYY'), 'ALVG': ('ALV.DE', 'ALIZY'), 'BAYGn': ('BAYN.DE', 'BAYRY'), 'BMW': ('BMW.DE', None), 'DBKGn': ('DBK.DE', 'DB'),
      'IBE': ('IBE.MC', 'IBDRY'), 'LVMH': ('MC.PA', 'LVMUY'), 'MBG': ('MBG.DE', 'MBGYY'), 'SAN': ('SAN.MC', 'SAN'), 'SIEGn': ('SIE.DE', 'SIEGY'), 'VOWG_p': ('VOW3.DE', 'VWAPY')}

def eu_stocks():
    """Home-listing daily bars in euros, dividend-adjusted. Starts in 2001: LVMH's 2000 bars are broken."""
    out = {}
    for s, (t, _) in EU.items():
        d = pd.read_parquet(RAW/f'eu/{t}.parquet'); d.index = pd.to_datetime(d.time, unit='s').dt.normalize(); out[s] = clean(d.loc[:, COLS].sort_index().loc['2001':].copy())
    return out

def us_listing(t):
    d = pd.read_csv(RAW/f'eu/adr_{t}.csv'); d.index = pd.to_datetime(d.timestamp, unit='s', utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
    return clean(d[COLS].copy())

def liquid(x):
    """Keep only the bars after the last stretch where 5+ of 50 days had no range or no volume (old thin listings, e.g. SW, FERG)."""
    thin = ((x.high == x.low) | (x.volume == 0)).rolling(50).sum() >= 5
    return x[thin[::-1].cummax()[::-1].eq(False)]

def stocks_long():
    """US daily bars 2010 on, keyed by ticker. Split-adjusted, not dividend-adjusted. Today's companies only (survivor-biased)."""
    d = pd.read_parquet(RAW/'long_us.parquet')
    d.index = pd.to_datetime(d.timestamp, unit='s', utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
    out = {t: clean(g.loc[CUT.get(t, '2010'):, COLS].copy()) for t, g in d.groupby('ticker')}
    return {t: x for t, x in ((t, liquid(x)) for t, x in out.items()) if len(x) > 260}
