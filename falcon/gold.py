"""Backup gold prices for when Binance futures refuses us: Twelve Data's free plan (XAU/USD spot), read through the signed-in Composio program. No key is stored here.
Spot and the Binance contract differ slightly, so bars are scaled to the contract's level by the last 5 shared daily closes. Silver and platinum are not on the free plan."""
import json, pathlib, subprocess, time
import pandas as pd
EXE = pathlib.Path.home()/'.composio/composio.exe'; COLS = ['open', 'high', 'low', 'close', 'volume']; KEEP = 600; _last = [0, None]

def ask():
    """Hourly spot bars, UTC, or None. One download per pass."""
    if time.time() - _last[0] < KEEP: return _last[1]
    h = None
    try:
        r = subprocess.run([str(EXE), 'execute', 'TWELVE_DATA_TIME_SERIES', '--account', 'prices', '-d', json.dumps(dict(symbol='XAU/USD', interval='1h', outputsize=240, timezone='UTC'))], capture_output=True, text=True, encoding='utf-8', timeout=60, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        x = json.loads(r.stdout); x = json.loads(pathlib.Path(x['outputFilePath']).read_text(encoding='utf-8')) if x.get('outputFilePath') else x; v = x.get('data', x)['values']
        h = pd.DataFrame([[float(k[c]) for c in COLS[:4]] for k in v], columns=COLS[:4], index=pd.to_datetime([k['datetime'] for k in v])).sort_index()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError): pass
    _last[:] = [time.time(), h]; return h

def days(cached, now=None):
    """Weekday UTC-day bars at the contract's price level, today's unfinished one included, or None. `cached` holds the contract's finished days."""
    h = ask(); now = now or pd.Timestamp.now('UTC').tz_localize(None)
    if h is None or h.empty or now - h.index[-1] > pd.Timedelta(hours=3): return None          # old prices (the market is shut, or a stuck feed) are not live prices
    h = h[h.index.normalize() > h.index[0].normalize()]; g = h.groupby(h.index.normalize()); d = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), volume=0.)); d = d[d.index.dayofweek < 5]
    r = (cached.close/d.close[d.index < now.normalize()]).dropna().iloc[-5:]
    if len(r) < 3 or (r - 1).abs().max() > .02: return None
    d[COLS[:4]] *= r.median(); return d
