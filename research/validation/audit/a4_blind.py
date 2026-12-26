"""Attack 2: A1 stock, A2 metal, B1 metal, T3 and T4 written again from the rule text only, with plain loops on the raw price files (no builder functions). Compared trade by trade."""
from common import *
import os; os.chdir(ROOT)
from falcon import data
from lib import ETF                     # only the list of funds to leave out
OUT = pathlib.Path(__file__).parent; res = []
def frame():
    d = pd.read_parquet('data/cache/us_all.parquet'); last = d.date.max(); have = set(d.ticker.unique()); B = {t: g.drop(columns='ticker').set_index('date') for t, g in d.groupby('ticker') if t not in ETF}
    for t, x in data.stocks_long().items():
        if t not in have and t not in ETF: B[t] = x.loc[:last, ['open', 'high', 'low', 'close', 'volume']]
    return B
B = frame(); K = pd.concat([x.close.rename(t) for t, x in B.items()], axis=1).sort_index(); K = K[K.notna().sum(axis=1) > 500]; cal = K.index; V = pd.concat([(x.close*x.volume).rename(t) for t, x in B.items()], axis=1).reindex(cal)
year = V.rolling(250, min_periods=200).mean(); members = {}; cur = []
for i in range(len(cal)):
    if i == 0 or cal[i].month != cal[i-1].month: cur = list(year.iloc[i].dropna().sort_values(ascending=False).index[:50])
    members[i] = set(cur)
ever = sorted(set().union(*members.values())); print('names that were ever in the 50:', len(ever), flush=True)
g = K.pct_change(fill_method=None).clip(-.5, .5).where(year.shift() > 5e6).mean(axis=1).fillna(0).to_numpy(); line = np.cumprod(1 + g); l200 = pd.Series(line).rolling(200).mean().to_numpy(); mup = line > l200
# strength among all liquid shares (60-day dollar volume of $5m)
liq = V.rolling(60, min_periods=20).mean() >= 5e6; st = sum(w*(K/K.shift(n) - 1) for w, n in ((.4, 63), (.2, 126), (.2, 189), (.2, 252))); RS = st.where(liq).rank(axis=1, pct=True)[ever]; RAW = st[ever]
def sma(x, n):
    o = np.full(len(x), np.nan); s = pd.Series(x).rolling(n).mean().to_numpy(); return s
def true_range(o, h, l, c): return np.array([h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i-1]), abs(l[i] - c[i-1])) for i in range(1, len(c))])
def one_account(tr, slots=8):
    """tr: (entry day, -rank, name, exit day, R). At most `slots` open; a trade that ends today still holds its place."""
    open_, keep = [], []
    for e, r, s, x, R in sorted(tr):
        open_ = [z for z in open_ if z >= e]
        if len(open_) < slots: open_.append(max(x, e)); keep.append((s, e, x, R))
    return pd.DataFrame(keep, columns=['sym', 'entry_date', 'exit_date', 'R'])
def compare(key, cls, mine, theirs):
    m = mine.merge(theirs[['sym', 'entry_date', 'R']], on=['sym', 'entry_date'], how='outer', suffixes=('', '_b'), indicator=True); b = m[m._merge == 'both']; res.append(dict(id=key, cls=cls, mine=len(mine), mine_R=mine.R.mean(), builder=len(theirs), builder_R=theirs.R.mean(), same_entry=len(b), same_result=int(((b.R - b.R_b).abs() < .005).sum()), only_mine=int((m._merge == 'left_only').sum()), only_builder=int((m._merge == 'right_only').sum()))); print(res[-1], flush=True)
# ---- A1 ----
tr = []
for s in ever:
    x = B[s]; x = x[x.index.isin(cal)]; ix = x.index; o, h, l, c = (x[k].to_numpy() for k in ('open', 'high', 'low', 'close')); a14 = sma(true_range(o, h, l, c), 14); m5, m50, m200 = sma(c, 5), sma(c, 50), sma(c, 200); up = dn = 0.; rsi = np.full(len(c), np.nan)
    for i in range(1, len(c)): d = c[i] - c[i-1]; up = .5*up + .5*max(d, 0) if i > 1 else max(d, 0); dn = .5*dn + .5*max(-d, 0) if i > 1 else max(-d, 0); rsi[i] = 100*up/(up + dn) if up + dn > 0 else 50.
    pos = cal.get_indexer(ix); rs = RS[s].reindex(ix).to_numpy(); free = 0
    for i in range(200, len(c) - 1):
        if ix[i] < T('2005-01-03') or i + 1 < free or s not in members[pos[i]] or c[i] <= 5: continue
        if not (c[i] > m50[i] > m200[i] and rs[i] >= .8 and rsi[i] < 10): continue
        lim = c[i] - .5*a14[i]; j = i + 1
        if not l[j] < lim: continue
        e = min(o[j], lim); r = 2.5*a14[i]; stop = e - r; k = j; px = None; sell = False
        while px is None:
            if k == len(c): k -= 1; px = c[k]; break
            if sell: px = o[k]; break
            if l[k] <= stop: px = stop if k == j else min(o[k], stop); break
            sell = c[k] > m5[k] or k - j + 1 >= 10; k += 1
        nights = (ix[k] - ix[j]).days; R = (px - e - .0007*(e + px))/r
        fin = sum(c[q-1]*(ix[q] - ix[q-1]).days for q in range(j + 1, k + 1))*.00022/r; free = k; tr.append((ix[j], -(c[i]/c[i-126] - 1), s, ix[k], R - fin))
compare('A1', 'stock', one_account(tr), trades('A1', 'stock'))
# ---- metals ----
W = data.stooq(); a2, b1, b1alt = [], [], []
def fin(c, ix, j, k, r, left=None): return sum((1. if left is None else left[q])*c[q-1]*(ix[q] - ix[q-1]).days for q in range(j + 1, k + 1))*.00026/r
for s in ('XAUUSD', 'XAGUSD', 'XPTUSD'):
    x = W[s]; ix = x.index; o, h, l, c = (x[k].to_numpy() for k in ('open', 'high', 'low', 'close')); a = sma(true_range(o, h, l, c), 14); m10, m50, m150, m200 = (sma(c, n) for n in (10, 50, 150, 200)); n = len(c); free = 0
    for i in range(252, n - 1):                     # A2: template, 20-day-high breakout, stop at most 8% or 2 ATR, breakeven +2R, half at +3R, then the 50-day (10-day after +6R)
        if ix[i] < T('2005-01-03') or i + 1 < free or not (c[i] > m50[i] > m150[i] > m200[i] > m200[i-22] and c[i] >= .75*h[i-251:i+1].max() and c[i] > h[i-20:i].max()): continue
        j = i + 1; e = o[j]; r = min(2*a[i], .08*e); stop = e - r; half = False; best = 0.; got = 0.; k = j; sell = False; left = {}; px = None
        while px is None:
            if k == n: k -= 1; px = c[k]; break
            left[k] = .5 if half else 1.
            if sell: px = o[k]; break
            if l[k] <= stop: px = stop if k == j else min(o[k], stop); break
            if not half and h[k] >= e + 3*r: got = .5*(e + 3*r if k == j else max(o[k], e + 3*r)); half = True
            if h[k] >= e + 2*r: stop = max(stop, e)
            best = max(best, (c[k] - e)/r)
            if half and c[k] < (m10[k] if best >= 6 else m50[k]): sell = True
            k += 1
        avg = got + (.5 if half else 1.)*px; a2.append((ix[j], -(c[i]/c[i-126] - 1), s, ix[k], (avg - e - .000164*(e + avg))/r - fin(c, ix, j, k, r, left))); free = k
    ema = np.zeros(n); ema[0] = c[0]
    for i in range(1, n): ema[i] = ema[i-1] + (c[i] - ema[i-1])*2/21
    for strict, sink in ((True, b1), (False, b1alt)):       # B1. False: the shortest reading of the text (no small print from the code)
        free = 0; prev = False
        for i in range(80, n - 1):
            dip = any(l[q] <= ema[q] for q in range(i - 4, i + 1)); hh = max(h[i-19:i+1]) > max(h[i-39:i-19]); ok = c[i] > h[i-1] and ema[i] > ema[i - (5 if strict else 1)] and c[i] > m50[i] and dip and hh and c[i] > ema[i]
            if strict: ok = ok and c[i] > o[i] and all(c[q] > ema[q] - a[i] for q in range(i - 4, i + 1))
            first = ok and not prev; prev = ok
            if not first or ix[i] < T('2005-01-03') or i + 1 < free: continue
            j = i + 1; e = o[j]; stop = min(l[i-4:i+1]) - (.1*a[i] if strict else 0); r = e - stop
            if r <= 0: continue
            old = max(h[i-19:i]); tg = min(old if old > c[i] + (.5*a[i] if strict else 0) else 9e9, e + 2*r)
            if tg <= e: continue
            k = j; sell = False; px = None
            while px is None:
                if k == n: k -= 1; px = c[k]; break
                if sell: px = o[k]; break
                if l[k] <= stop: px = stop if k == j else min(o[k], stop); break
                if h[k] >= tg: px = tg if k == j else max(o[k], tg); break
                sell = k - j + 1 >= 30; k += 1
            sink.append((ix[j], -(c[i]/c[i-126] - 1) if i >= 126 else 0, s, ix[k], (px - e - .000164*(e + px))/r - fin(c, ix, j, k, r))); free = k
compare('A2', 'metal', one_account(a2), trades('A2', 'metal')); compare('B1', 'metal', one_account(b1), trades('B1', 'metal')); compare('B1 text only', 'metal', one_account(b1alt), trades('B1', 'metal'))
# ---- T3 gap up, T4 smooth leaders: one pass over the calendar ----
P = {}
for s in ever:
    x = B[s].reindex(cal); o, h, l, c, v = (x[k].to_numpy(float) for k in ('open', 'high', 'low', 'close', 'volume')); pc = np.r_[np.nan, c[:-1]]; t_ = np.nanmax(np.vstack([h - l, abs(h - pc), abs(l - pc)]), axis=0); t_[np.isnan(pc) | np.isnan(c)] = np.nan; ret = pd.Series(c/pc - 1); P[s] = dict(o=o, l=l, c=c, a=pd.Series(t_).rolling(20, min_periods=15).mean().to_numpy(), vx=v/pd.Series(np.r_[np.nan, v[:-1]]).rolling(50, min_periods=30).mean().to_numpy(), sm=(c/np.r_[np.full(126, np.nan), c[:-126]] - 1)/(ret.rolling(126, min_periods=63).std().to_numpy()*np.sqrt(126)), pc=pc)
def signal(kind, i):
    if not mup[i]: return []
    if kind == 'T4':
        if cal[i].to_period('W') == cal[i-1].to_period('W'): return []
        return sorted((-P[s]['sm'][i], s) for s in members[i] if P[s]['c'][i] > 5 and P[s]['sm'][i] > 0)[:3]
    return sorted((-RAW[s].iat[i], s) for s in members[i] if P[s]['c'][i] > 5 and P[s]['o'][i] >= 1.05*P[s]['pc'][i] and P[s]['c'][i] >= P[s]['o'][i] and P[s]['vx'][i] >= 2 and RAW[s].iat[i] == RAW[s].iat[i])
for kind, hold, slots in (('T3', 60, 8), ('T4', 20, 6)):
    held, done, i0 = {}, [], cal.searchsorted(T('2005-02-01')); todo = signal(kind, i0)
    for i in range(i0 + 1, len(cal)):
        day = cal[i]; block = set(); busy_intraday = 0
        for s in list(held):
            p = held[s]; q = P[s]
            if np.isnan(q['c'][i]): continue
            if p['sell']: px = q['o'][i]
            elif q['l'][i] <= p['stop']:
                px = min(q['o'][i], p['stop'])
                if q['o'][i] > p['stop']: busy_intraday += 1; block.add(s)
            else: p['n'] += 1; p['sell'] = p['n'] >= hold; continue
            done.append((s, p['d'], day, p['e'], px, p['r'])); del held[s]
        new = 0
        for _, s in todo:
            if new >= 3 or len(held) + busy_intraday >= slots: break
            q = P[s]; e = q['o'][i]; A = q['a'][i-1]
            if s in held or s in block or not e > 0 or not A > 0 or 3*A >= .5*e: continue
            new += 1; r = max(3*A, .005*e)
            if q['l'][i] <= e - r: done.append((s, day, day, e, e - r, r)); busy_intraday += 1; continue
            held[s] = dict(d=day, e=e, r=r, stop=e - r, n=1, sell=hold <= 1)
        todo = signal(kind, i)
    done += [(s, p['d'], cal[-1], p['e'], P[s]['c'][-1], p['r']) for s, p in held.items()]; m = pd.DataFrame(done, columns='sym entry_date exit_date e x r'.split()); m['R'] = (m.x - m.e - .0007*(m.e + m.x) - .00022*m.e*(m.exit_date - m.entry_date).dt.days)/m.r; compare(kind, 'stock', m, trades(kind, 'stock'))
pd.DataFrame(res).round(4).to_csv(OUT/'out_blind.csv', index=False)
