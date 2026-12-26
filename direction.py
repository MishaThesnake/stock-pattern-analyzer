"""Can simple signals call market direction better than always guessing the usual direction? Usage: python direction.py  (writes reports/direction.csv)

Fixed before looking: horizons 5 and 20 trading days; each forecast uses only bars up to that close; the learned model is refitted each
January on outcomes already known. The yardstick ("base") always calls whichever direction was more common so far in that market.
A signal counts as PROVEN only if its accuracy gain over base is above 0 in both halves and its 90% range is above 0."""
import numpy as np, pandas as pd
from falcon import data
from falcon.strategies import rsi
MARKETS = ('US500', 'US100', 'GER40', 'JP225', 'XAUUSD', 'XAGUSD', 'BTCUSD', 'ETHUSD'); HORIZONS = (5, 20)
FEATS = ['d200', 'd50', 'm20', 'm60', 'm250', 'rsi14', 'volr', 'dd']

def feats(d):
    c = d.close; r = np.log(c).diff(); v = r.rolling(60).std(); f = pd.DataFrame(index=d.index)
    for n in (200, 50): f[f'd{n}'] = np.log(c/c.rolling(n).mean())/(v*np.sqrt(n))
    for n in (20, 60, 250): f[f'm{n}'] = np.log(c/c.shift(n))/(v*np.sqrt(n))
    f['rsi14'] = (rsi(c, 14) - 50)/20; f['volr'] = np.log(r.rolling(20).std()/r.rolling(250).std()); f['dd'] = np.log(c/c.rolling(250).max())/(v*np.sqrt(250))
    return f.replace([np.inf, -np.inf], np.nan)

def fit(X, y, l2=50.):
    """Ridge logistic regression by Newton steps. Returns coefficients, intercept first (not penalised)."""
    X = np.c_[np.ones(len(X)), X]; w = np.zeros(X.shape[1]); P = np.eye(len(w))*l2; P[0, 0] = 0
    for _ in range(25):
        p = 1/(1 + np.exp(-X @ w)); s = np.linalg.solve((X*(p*(1-p))[:, None]).T @ X + P, X.T @ (y - p) - P @ w); w += s
        if abs(s).max() < 1e-8: break
    return w
def prob(w, X): return 1/(1 + np.exp(-np.c_[np.ones(len(X)), X] @ w))

def panel(world, h):
    """One row per market and day: features, outcome `up` after h bars (NaN if not known yet) and the date it became known."""
    out = []
    for s, d in world.items():
        f = feats(d); c = d.close; f['up'] = (c.shift(-h) > c).astype(float).where(c.shift(-h).notna())
        f['known'] = pd.Series(d.index, d.index).shift(-h); f['sym'] = s; f['date'] = d.index
        f['base'] = f.up.shift(h).expanding(250).mean()                          # share of up periods already known that day
        out.append(f.dropna(subset=FEATS + ['base']))
    return pd.concat(out, ignore_index=True)

def learned(p, first=None):
    """Walk-forward probability of up, pooled over markets, refitted every January. Needs 5 years of data first."""
    q = pd.Series(np.nan, p.index); yrs = p.date.dt.year
    for y in range(p.date.min().year + 6, p.date.max().year + 1):
        tr = p[(p.known < pd.Timestamp(y, 1, 1)) & p.up.notna()]; te = yrs == y
        if te.any() and (first is None or y >= first): q[te] = prob(fit(tr[FEATS].to_numpy(), tr.up.to_numpy()), p.loc[te, FEATS].to_numpy())
    return q

def calls(p):
    b = p.base >= .5
    return {'base': b, 'above 200-day average': p.d200 > 0, '50-day momentum side': p.d50 > 0, '12-month momentum': p.m250 > 0, '1-month momentum': p.m20 > 0,
            'fade 1-month move': p.m20 <= 0, 'base, but down if below 200-day and falling': b & ~((p.d200 < 0) & (p.m60 < 0)), 'learned model': p.learned >= .5}

def boot(gain, date, n=2000):
    """90% range of mean gain, resampling calendar quarters across all markets at once."""
    g = gain.groupby(date.dt.to_period('Q')).agg(['sum', 'count']).to_numpy(); x = g[np.random.default_rng(0).integers(0, len(g), (n, len(g)))].sum(1); return np.percentile(x[:, 0]/x[:, 1], [5, 95])

def load(start='1970-01-01'):
    w, _ = data.extend(data.stooq(start), False); return {s: d for s, d in {**w, **data.crypto(False)}.items() if s in MARKETS}

# ---- live log: every forecast is saved before the outcome is known, then scored when its period ends ----
SCHEMA = '''create table if not exists forecasts(made_on text, sym text, days integer, p_up real, usual real, up integer, scored_on text, primary key(made_on, sym, days))'''
MIN_QUARTERS = 4

def record(con, world, now=None):
    """Log today's forecast per market and horizon, and score the ones whose period has ended. Returns today's forecasts."""
    con.execute(SCHEMA); now = now or pd.Timestamp.now('UTC').tz_localize(None).normalize(); new = []
    for d, s, h in con.execute('select made_on, sym, days from forecasts where up is null').fetchall():
        c = world[s].close if s in world else pd.Series(dtype=float); i = c.index.get_indexer([pd.Timestamp(d)])[0] if len(c) else -1
        if i >= 0 and i + h < len(c): con.execute('update forecasts set up=?, scored_on=? where made_on=? and sym=? and days=?', (int(c.iloc[i+h] > c.iloc[i]), str(c.index[i+h].date()), d, s, h))
    for h in HORIZONS:
        p = panel(world, h); p['learned'] = learned(p, p.date.max().year - 1); last = p.groupby('sym').tail(1)
        for r in last[(now - last.date).dt.days <= 4].itertuples():
            con.execute('insert or ignore into forecasts(made_on, sym, days, p_up, usual) values(?,?,?,?,?)', (str(r.date.date()), r.sym, h, float(r.learned), float(r.base))); new.append((r.sym, h, r.learned, r.base))
    con.commit(); return new

def scoreboard(con):
    """Live accuracy of the model against always calling the usual direction."""
    con.execute(SCHEMA); t = pd.read_sql('select * from forecasts', con); L = []
    for h, g in t.groupby('days'):
        k = g[g.up.notna()]
        if k.empty: L.append(f'{h}-day: {len(g)} forecasts logged, none finished yet.'); continue
        ok, b = (k.p_up >= .5) == (k.up == 1), (k.usual >= .5) == (k.up == 1); q = pd.to_datetime(k.made_on).dt.to_period('Q').nunique()
        v = f'too early to judge ({q} of {MIN_QUARTERS} quarters)'
        if q >= MIN_QUARTERS: lo, hi = boot(ok.astype(float) - b, pd.to_datetime(k.made_on)); v = 'better than the usual-direction guess' if lo > 0 else 'worse than the usual-direction guess' if hi < 0 else 'no clear difference'
        L.append(f'{h}-day: model right {100*ok.mean():.0f}%, usual-direction guess {100*b.mean():.0f}%, {len(k)} finished, {len(g)-len(k)} open. Verdict: {v}.')
    return L

def report(con):
    f = record(con, load()); w = {}
    for s, h, p, b in f: w.setdefault(s, {})[h] = (p, b)
    cell = lambda x: f'{100*x[0]:.0f}% (usual {100*x[1]:.0f}%)' if x else '-'
    L = ['## Market direction: chance of being higher', '', '| Market | 5 trading days | 20 trading days |', '|---|---|---|'] + [f'| {s} | {cell(v.get(5))} | {cell(v.get(20))} |' for s, v in w.items()]
    return L + ['', '- UNPROVEN: in the 1977-2026 test this model was no better than always guessing the usual direction. Do not trade on it.'] + ['- Live score, '+x for x in scoreboard(con)]

if __name__ == '__main__':
    W = load(); print({s: (str(d.index[0].date()), len(d)) for s, d in W.items()}); rows = []; per = []
    for h in HORIZONS:
        p = panel(W, h); p['learned'] = learned(p); p = p[p.learned.notna() & p.up.notna()]; up = p.up == 1; C = calls(p); mid = p.date.quantile(.5); base = (C['base'] == up)
        for n, c in C.items():
            ok = c == up; g = ok.astype(float) - base; lo, hi = boot(g, p.date); o = dict(days=h, signal=n, calls=len(p), accuracy=100*ok.mean(), gain=100*g.mean(), lo90=100*lo, hi90=100*hi, half1=100*g[p.date <= mid].mean(), half2=100*g[p.date > mid].mean(),
                 right_when_up=100*up[c].mean(), right_when_down=100*(~up[~c]).mean() if (~c).any() else np.nan, pct_down_calls=100*(~c).mean())
            o['proven'] = n != 'base' and lo > 0 and o['half1'] > 0 and o['half2'] > 0; rows.append(o)
            if n in ('base', 'above 200-day average', 'learned model'): per.append(ok.groupby(p.sym).mean().mul(100).round(1).rename(f'{h}d {n}'))
        k = pd.cut(p.learned, [0, .4, .45, .5, .55, .6, .65, 1]); print(f'\n{h}d learned model: stated chance vs what happened; from {p.date.min().date()}'); print(p.groupby(k, observed=True).agg(n=('up', 'size'), stated=('learned', 'mean'), happened=('up', 'mean')).round(3).to_string())
        for t in (.55, .6):      # only the confident calls, against the usual-direction guess on the same days
            z = p[(p.learned >= t) | (p.learned <= 1-t)]; g = ((z.learned >= .5) == (z.up == 1)).astype(float) - ((z.base >= .5) == (z.up == 1)); lo, hi = boot(g, z.date)
            print(f'confident >= {t:.0%}: {len(z)} calls, right {100*((z.learned >= .5) == (z.up == 1)).mean():.1f}%, usual guess {100*((z.base >= .5) == (z.up == 1)).mean():.1f}%, gain range {100*lo:+.1f}..{100*hi:+.1f}')
        print('squared error: base %.4f, learned %.4f (lower is better)' % (((p.base - p.up)**2).mean(), ((p.learned - p.up)**2).mean()))
    d = pd.DataFrame(rows).round(1); d.to_csv('reports/direction.csv', index=False); pd.set_option('display.width', 250); print(d.to_string(index=False)); print(pd.concat(per, axis=1).to_string())
