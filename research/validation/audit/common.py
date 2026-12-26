"""Shared loaders for the audit. Reads the builder's saved trades; benchmarks and tests are written here."""
import sys, pickle, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'research/validation'), str(ROOT/'research/lab'), str(ROOT/'research/round2'), str(ROOT/'research/round3'), str(ROOT/'research/champions'), str(ROOT)]
import numpy as np, pandas as pd
T = pd.Timestamp; AB = ('A1', 'A2', 'A3', 'B1', 'B2', 'B3', 'B4', 'B5', 'B6')
VAL = ROOT/'data/cache/val'
CAND = [('A1', 'stock'), ('A2', 'metal'), ('B1', 'metal'), ('T1', 'stock'), ('T2', 'stock'), ('T3', 'stock'), ('T4', 'stock'), ('T5', 'stock')]
NEAR = [('A2', 'stock'), ('A3', 'index'), ('A2', 'crypto'), ('T6', 'fx')]
SIDE = dict(stock=.0007, crypto=.00115, metal=.000164, index=.0002); NIGHT = dict(stock=.00022, crypto=.000822, metal=.00026, index=.00026)
def raw(i, c): return pickle.load(open(VAL/(f'AB_{i}_{c}.pkl' if i in AB else f'RS_{i}.pkl'), 'rb'))
def trades(i, c, what='base'):
    """What one account could take (8 places for A and B)."""
    from engine import account
    q = raw(i, c); t = q['base'] if what == 'base' else q['mods'][what]; t = account(t) if i in AB else t.copy(); t = t.reset_index(drop=True)
    t['nights'] = (t.exit_date - t.entry_date).dt.days; t['swap'] = NIGHT.get(c, np.nan)*t.nights*t.e/t.r if c in NIGHT else np.nan; t['gross'] = t.R + t.cost + t.swap; return t
def mci(t, col='R', B=4000, q=(5, 95), seed=1, by='M'):
    g = t.groupby(t.entry_date.dt.to_period(by))[col].agg(['sum', 'count']).to_numpy(); x = g[np.random.default_rng(seed).integers(0, len(g), (B, len(g)))].sum(1); m = x[:, 0]/x[:, 1]; return (*np.percentile(m, q), (m <= 0).mean())
def show(df, d=3): pd.set_option('display.width', 250, 'display.max_columns', 60, 'display.max_rows', 200); print(df.round(d).to_string(index=False), flush=True)
def ndx():
    """Nasdaq-100 price index from the Stooq file (the only US index in the project from 2004)."""
    from falcon import data; return data.stooq()['US100'][['open', 'close']]
