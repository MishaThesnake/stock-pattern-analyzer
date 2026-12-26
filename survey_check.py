"""Second look at the survey's crypto and metal winners. Usage: python survey_check.py  (writes reports/survey_check.csv)
1. Crypto on Binance coins FTMO does not list, delisted ones included (removes the 'only survivors' flattery).
2. Same account for every strategy: 0.5% risk, at most 8 open trades, marked to each close. Ours goes through the same account."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests
import rank, survey
from backtest import load
from falcon import data
from falcon.engine import Book, run
from falcon.strategies import features
from stocks17y import ci
T = pd.Timestamp; A, MID, END = T('2018-01-01'), T('2022-06-30'), survey.END; PICK = ['Turtle 20-day breakout', 'Turtle 55-day breakout', 'Bollinger breakout', 'MACD cross above 200-day']
SKIP = {'VEN', 'BCC', 'BCHABC', 'XZC', 'ERD', 'NANO', 'PAXG', 'XAUT', 'WBTC', 'WBETH', 'BNSOL', 'BTCB', 'BETH'}        # old names of listed coins, or trackers of BTC, ETH, SOL and gold

def unseen():
    """First unbroken stretch of each coin's history: a gap of 5+ days usually means the ticker was reused for a new coin."""
    have = {data.CRYPTO_ALIAS.get(r['symbol'][:-3], r['symbol'][:-3]) for r in data.ftmo() if r['class'] == 'Crypto'}
    names = [x['baseAsset'] for x in json.load(open('data/cache/exinfo.json'))['symbols'] if x['quoteAsset'] == 'USDT']; names = [n for n in names if n not in have | SKIP and n.isascii() and not (n.endswith(('UP', 'DOWN', 'BULL', 'BEAR')) and len(n) > 4 and n != 'SYRUP')]
    def get(n):
        f = data.CACHE/f'{n}USDT.csv'
        for w in (2, 5, 0):
            try: return n, pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else data._binance(n + 'USDT')
            except requests.RequestException: time.sleep(w)
            except Exception as e: return n, None
        return n, None
    with ThreadPoolExecutor(4) as ex: got = dict(ex.map(get, names))
    out, bad = {}, [n for n, d in got.items() if d is None]
    for n, d in got.items():
        if d is None or len(d) < 300: continue
        g = np.flatnonzero(d.index.to_series().diff().dt.days > 5); d = d.iloc[:g[0]] if len(g) else d
        if len(d) >= 300 and ((d.high - d.low)/d.close).median() > .01: out[n] = d          # the range test removes stablecoins and currencies
    print(f'{len(names)} pairs, {len(out)} usable, {sum(d.index[-1] < T("2026-12-01") for d in out.values())} of them delisted or renamed, failed downloads {len(bad)}', flush=True); return out

def book(world, cls, name, a, e):
    rows = []
    for s, d in world.items():
        en, ex, k, n, _ = survey.setups(d)[name]; pc = d.close.shift(); atr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1).rolling(20).mean().shift()
        for x in survey.trades(d, cls, np.flatnonzero(en & (d.index >= a) & (d.index <= e)), ex, k, n): rows.append((*x, s, d.open[x[0]], k*atr[x[0]]))
    return pd.DataFrame(rows, columns=['entry_date', 'exit_date', 'R', 'cost', 'sym', 'e', 'r'])

def ours(world, cls, a, e, mult=1.):
    B = {s: Book(s, cls, features(d, cls)) for s, d in world.items()}; sig = {}
    for s, b in B.items():
        r = rank.rules('trend', b.f, cls)
        for d in r.index[r.all(axis=1)] if len(r) else []: sig.setdefault(d, []).append((0., s, 'trend', b.idx[d]))
    return run(B, sig, a, e, max_open=99999, risk=1e-6, mult=mult)[1]

def account(t, world, a, e, risk=.005, cap=8, seeds=4):
    """Average over shuffled orders, because same-day signals compete for the 8 places. Needs e and r to mark open trades."""
    C = pd.DataFrame({s: world[s].close for s in t.sym.unique()}).ffill(); days = C.index[(C.index >= a) & (C.index <= e)]; res = []
    for k in range(seeds):
        q = t.sample(frac=1, random_state=k).sort_values('entry_date', kind='stable'); by = {d: g for d, g in q.groupby('entry_date')}; bal, live, eq = 1., [], []
        for d in days:
            for x in [x for x in live if x[1] <= d and x[5] != d]: bal += x[2]*x[4]; live.remove(x)
            for x in by.get(d, pd.DataFrame()).itertuples():
                if len(live) < cap:
                    if x.exit_date <= d: bal += x.R*risk*bal
                    else: live.append((x.sym, x.exit_date, x.R, (x.e, x.r), risk*bal, d))
            eq.append(bal + sum(z[4]*(C.at[d, z[0]] - z[3][0])/z[3][1] for z in live))
        s = pd.Series(eq, days); y = (days[-1] - days[0]).days/365.25; h = s[MID:] if MID > a else s; res.append((100*(s.iloc[-1]**(1/y) - 1), 100*(s/s.cummax() - 1).min(), 100*((h.iloc[-1]/h.iloc[0])**(365.25/(h.index[-1] - h.index[0]).days) - 1)))
    return np.mean(res, axis=0)

def line(group, name, t, world, a, e, mid, t2=None):
    lo, hi = ci(t); p = account(t, world, a, e) if {'e', 'r'} <= set(t) else (np.nan,)*3
    return dict(group=group, strategy=name, trades=len(t), win=100*(t.R > 0).mean(), avgR=t.R.mean(), lo90=lo, hi90=hi, half1=t[t.entry_date <= mid].R.mean(), half2=t[t.entry_date > mid].R.mean(), avgR_2x=(t.R - t.cost).mean() if t2 is None else t2.R.mean(), pct_yr=p[0], maxdd=p[1], pct_yr_after_mid2022=p[2])

if __name__ == '__main__':
    new = unseen(); old = data.crypto(False); met = {s: d for s, d in data.stooq('1970-01-01').items() if s in data.METALS}; R = []
    liquid = {n: d for n, d in new.items()}
    for g, w in (('FTMO coins', old), ('other coins (unseen)', liquid)):
        for n in PICK:
            t = book(w, 'crypto', n, A, END)
            if g != 'FTMO coins':
                dv = {s: (d.close*d.volume).rolling(20).mean() for s, d in w.items()}; t = t[[dv[s].get(x - pd.Timedelta(days=1), 0) >= 5e6 for s, x in zip(t.sym, t.entry_date)]]      # $5m+ a day, known before entry
            R.append(line(g, n, t, w, A, END, MID))
        t, t2 = ours(w, 'crypto', A, END), ours(w, 'crypto', A, END, 2.)
        if g != 'FTMO coins': ok = lambda t: t[[dv[s].asof(x - pd.Timedelta(days=1)) >= 5e6 for s, x in zip(t.sym, t.entry_date)]]; t, t2 = ok(t), ok(t2)
        R.append(line(g, 'OURS (7 rules)', t, w, A, END, MID, t2)); print(pd.DataFrame(R).round(2).to_string(index=False), flush=True)
    m0, m1 = T('2006-01-01'), T('2016-06-30')
    for n in ('MACD cross above 200-day', 'New 52-week high'): R.append(line('metals', n, book(met, 'metal', n, m0, END), met, m0, END, m1))
    R.append(line('metals', 'OURS (6 rules)', ours(met, 'metal', m0, END), met, m0, END, m1, ours(met, 'metal', m0, END, 2.)))
    d = pd.DataFrame(R).round(2); d.to_csv('reports/survey_check.csv', index=False); pd.set_option('display.width', 260); print(d.to_string(index=False))
