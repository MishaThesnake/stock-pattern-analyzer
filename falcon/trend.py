"""Market trend rule for the graded setups (research/market_trend.py, reports/market_trend.csv, 2026-12-21).
Stocks: the average US share must be above its 200-day average. Crypto: Bitcoin must be above its 50-day average. Metals: none, the test did not support one.
Every live book gets a column mkt_ok. A row without it, or without enough history, counts as NOT ok, so missing data never lets a trade through."""
import pandas as pd
DAYS = {'stock': 200, 'crypto': 50}; WORDS = {'stock': 'US market above its 200-day average', 'crypto': 'Bitcoin above its 50-day average'}
def up(cls, line): return line > line.rolling(DAYS[cls]).mean()
def mark(B, stock=None):
    """stock: market line for shares. Bitcoin's line comes from the books."""
    line = {'stock': stock, 'crypto': B['BTCUSD'].f.close if 'BTCUSD' in B else None}
    for b in B.values():
        if b.cls not in DAYS: b.f['mkt_ok'] = True; continue
        L = line[b.cls]; b.f['mkt_ok'] = False if L is None else up(b.cls, L).astype(float).reindex(b.f.index, method='ffill', tolerance=pd.Timedelta(days=5)).eq(1)
    return B
def ok(row, cls): return cls not in DAYS or bool(row.get('mkt_ok', False))
