"""Crypto without hindsight: on each past day only the 30 coins with the highest dollar volume at that time can be traded, delisted ones included.
Usage: python pit_crypto.py  (writes reports/pit_crypto.csv)"""
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import survey_check as S
from falcon import data
A, MID, END = S.A, S.MID, S.END
def world():
    old = data.crypto(False); new = S.unseen(); return old, {**old, **new}
def member(w, days, least, n=30):
    v = pd.DataFrame({s: (d.close*d.volume).rolling(days, min_periods=least).mean() for s, d in w.items()}); return v.rank(axis=1, ascending=False).le(n)
def one(name):
    old, w = world(); rows = []; M = {'top 30 by last 20 days volume': member(w, 20, 20), 'top 30 by last year volume': member(w, 365, 200)}
    if name == 'OURS (7 rules)': t, t2 = S.ours(w, 'crypto', A, END), S.ours(w, 'crypto', A, END, 2.); t['e'], t['r'] = t.entry, t.entry - t.stop0
    else: t, t2 = S.book(w, 'crypto', name, A, END), None
    def pick(t, m): return t[[bool(m[s].get(x - pd.Timedelta(days=1), False)) for s, x in zip(t.sym, t.entry_date)]]
    for g, m in M.items():
        q = pick(t, m); r = S.line(g, name, q, w, A, END, MID, None if t2 is None else pick(t2, m)); f = q.sym.isin(old)
        rows.append({**r, 'on_todays_FTMO_coins': q[f].R.mean(), 'on_the_rest': q[~f].R.mean(), 'n_rest': int((~f).sum())})
    q = t[t.sym.isin(old)]; rows.append(S.line("today's FTMO coins (hindsight)", name, q, w, A, END, MID, None if t2 is None else t2[t2.sym.isin(old)])); return rows
if __name__ == '__main__':
    names = ['OURS (7 rules)'] + S.PICK
    with ProcessPoolExecutor(3) as ex: d = pd.DataFrame([r for x in ex.map(one, names) for r in x]).round(2).sort_values(['group', 'strategy'])
    d.to_csv('reports/pit_crypto.csv', index=False)
    q = d[(d.strategy == names[0]) & d.group.str.startswith('top 30')].sort_values('avgR').iloc[[0]]      # the weaker of the two versions sets the live grade
    pd.DataFrame(dict(strat='trend', market='crypto', n=q.trades, win=q.win, avgR=q.avgR, se=((q.hi90 - q.lo90)/3.29).round(3), early=q.half1, late=q.half2)).to_csv('reports/crypto_table.csv', index=False)
    pd.set_option('display.width', 300, 'display.max_columns', 30); print(d.to_string(index=False))
