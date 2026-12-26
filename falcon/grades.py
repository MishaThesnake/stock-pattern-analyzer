"""Grade = how well this setup has tested on this market after FTMO costs. It is NOT a forecast for one trade.
(A chart-feature score was tried first and dropped: its 'A' trend trades did worse than its 'C' ones.)"""
import csv, pathlib
TABLE = pathlib.Path(__file__).resolve().parent.parent/'reports/strategy_table.csv'
STOCKS = TABLE.with_name('stock_table.csv')
CRYPTO = TABLE.with_name('crypto_table.csv')          # pit_crypto.py: top 30 coins as ranked on each past day, not today's survivors

def grade(avg, se, early, late):
    t = avg/se if se else 0
    if avg >= .3 and t >= 2 and early > 0 and late > 0: return 'A+'
    if avg >= .1 and t >= 2 and late > 0: return 'A'
    if avg > 0 and t >= 2 and early > 0 and late > 0: return 'B'
    if avg >= .1 and t >= 2 or avg > 0: return 'C'
    return 'D' if avg > -.1 else 'F'

def table():
    out = {}; rows = [r for r in csv.DictReader(open(TABLE)) if 'stock' not in r['market']]
    for r in rows + list(csv.DictReader(open(STOCKS))):   # stocks: the 2011-2026 test on about 500 names
        v = [float(r[k] or 0) for k in ('avgR', 'se', 'early', 'late')]
        out[r['strat'], r['market']] = dict(grade=grade(*v), win=float(r['win']), avgR=v[0], n=int(r['n']))
    for r in csv.DictReader(open(CRYPTO)):
        v = [float(r[k]) for k in ('avgR', 'se', 'early', 'late')]; out[r['strat'], r['market']] = dict(grade=grade(*v), win=float(r['win']), avgR=v[0], n=int(r['n']))
    return out
