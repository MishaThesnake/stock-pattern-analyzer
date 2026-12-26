"""Full US market, daily, split adjusted, to 2026-03 (Hugging Face copy vessel888/us-stocks-daily-all, no licence or source stated; looks like Yahoo). -> data/cache/us_all.parquet
Drops tickers with impossible bars and keeps only stocks that ever traded $5M a day."""
import glob, re
import pandas as pd
def main():
    d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob('data/raw/us_all/*.parquet'))], ignore_index=True); d.columns = [c.lower() for c in d.columns]; d['date'] = pd.to_datetime(d.date); d['ticker'] = d.ticker.astype(str)
    n0 = d.ticker.nunique(); d = d.drop_duplicates(['ticker', 'date']); bad = (d.low > d[['open', 'close']].min(axis=1)*1.0001) | (d.high < d[['open', 'close']].max(axis=1)*.9999) | (d[['open', 'high', 'low', 'close']].min(axis=1) <= 0) | d[['open', 'high', 'low', 'close', 'volume']].isna().any(axis=1)
    print('tickers', n0, 'rows', len(d), 'bad bars', int(bad.sum())); last = d.groupby('ticker').date.max(); print('last dates:', last.value_counts().head(5).to_dict(), '| ended before 2026:', int((last < '2026-01-01').sum()))
    d = d[~bad & (d.date >= '2004-01-01')]; dv = d.close*d.volume; m = dv.groupby(d.ticker).transform(lambda x: x.rolling(20).mean().max()); d = d[m >= 5e6]
    d = d.sort_values(['ticker', 'date']).reset_index(drop=True); d.to_parquet('data/cache/us_all.parquet'); print('kept', d.ticker.nunique(), 'tickers', len(d), 'rows', d.date.min(), d.date.max()); print(d.groupby(d.date.dt.year).ticker.nunique().to_dict())
    for t in ['SIVB', 'TWTR', 'BBBY', 'FRC', 'AKTS', 'CDTX', 'RKLB', 'QQQ', 'SPY', 'CVNA', 'SMCI', 'HOOD', 'LEHMQ', 'ATVI']: print(t, str(last.get(t)), end='; ')
if __name__ == '__main__': main()
