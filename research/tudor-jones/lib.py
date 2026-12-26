"""Tudor-Jones desk: data, costs and a causal portfolio simulator for a diversified long/short trend book on FTMO's macro markets.
Daily OANDA bars that end at 17:00 New York. Signal on a completed bar, fill at that market's next open, stop first, gaps fill at the open."""
import csv, pathlib, sys
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); HERE = pathlib.Path(__file__).resolve().parent
RAW = ROOT/'data/raw'; HOLD = pd.Timestamp('2019-01-01')

# FTMO code -> (OANDA file, group, multiplier that turns the OANDA price into FTMO's quoting unit)
M = {}
def _add(group, names, mult=1.):
    for n in names.split(): f, o = (n.split('=') + [None])[:2]; M[f] = (o or f.replace('/', ''), group, mult)
_add('fx', 'AUD/USD GBP/USD EUR/USD NZD/USD USD/CAD USD/CHF USD/JPY')
_add('fx', 'AUD/CAD AUD/JPY AUD/NZD AUD/CHF GBP/AUD GBP/CAD GBP/JPY GBP/NZD GBP/CHF CAD/JPY CAD/CHF EUR/AUD EUR/GBP EUR/CAD EUR/JPY EUR/CHF EUR/NZD NZD/CAD NZD/CHF NZD/JPY CHF/JPY')
_add('exotic', 'EUR/CZK EUR/HUF EUR/NOK EUR/PLN USD/CNH USD/CZK USD/HUF USD/MXN USD/NOK USD/PLN USD/SEK USD/ZAR')
_add('precious', 'XAU/USD XAG/USD XPD/USD XPT/USD'); _add('copper', 'XCU/USD', 100.)
_add('index', 'AUS200.cash=AU200AUD US30.cash=US30USD SPN35.cash=ESPIXEUR EU50.cash=EU50EUR FRA40.cash=FR40EUR GER40.cash=DE30EUR HK50.cash=HK33HKD JP225.cash=JP225USD N25.cash=NL25EUR US100.cash=NAS100USD US500.cash=SPX500USD UK100.cash=UK100GBP US2000.cash=US2000USD')
_add('energy', 'UKOIL.cash=BCOUSD USOIL.cash=WTICOUSD NATGAS.cash=NATGASUSD')
_add('crops', 'CORN.c=CORNUSD SOYBEAN.c=SOYBNUSD WHEAT.c=WHEATUSD SUGAR.c=SUGARUSD', 100.)
MAJOR = set('AUD/USD GBP/USD EUR/USD NZD/USD USD/CAD USD/CHF USD/JPY'.split())
BIG = {'US30.cash', 'US100.cash', 'US500.cash', 'GER40.cash', 'UK100.cash', 'EU50.cash', 'JP225.cash'}

def spread(s, g):
    if g == 'fx': return .012 if s in MAJOR else .025
    if g == 'exotic': return .08
    if g == 'index': return .02 if s in BIG else .04
    if s == 'XAU/USD': return .03
    if g in ('precious', 'copper'): return .06
    return .15 if s.startswith('NATGAS') or g == 'crops' else .05

def raw(sym):
    """One market's clean daily bars, indexed by trading day (a bar that starts 17:00 Sunday is Monday's)."""
    d = pd.read_parquet(RAW/f'oanda_{sym}_D.parquet'); t = pd.to_datetime(d.time, unit='s', utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
    d.index = (t + pd.Timedelta(hours=7)).dt.normalize(); d.index.name = None; d = d[~d.index.duplicated()].sort_index()[['open', 'high', 'low', 'close', 'volume']]
    d = d[(d.index.dayofweek < 5) & (d[['open', 'high', 'low', 'close']] > 0).all(axis=1)]
    d['high'], d['low'] = d[['open', 'high', 'low', 'close']].max(axis=1), d[['open', 'high', 'low', 'close']].min(axis=1); return d

def costs():
    """{FTMO code: dict(side % per side, swap=(long, short) % of price a night)}; a positive swap counts as zero. Today's price turns points into %."""
    K = {r['code']: r for r in csv.DictReader(open(ROOT/'knowledge/ftmo_all.csv', encoding='utf-8'))}; out = {}
    last = {s: raw(o).close.iloc[-1]*m for s, (o, g, m) in M.items() if (RAW/f'oanda_{o}_D.parquet').exists()}
    usd = {'USD': 1., **{s[:3]: p for s, p in last.items() if s.endswith('/USD') and s[0] != 'X'}, **{s[4:]: 1/p for s, p in last.items() if s.startswith('USD/')}}
    for s, p in last.items():
        k = K[s]; pt = 10.**-int(k['digits']); c = float(k['commission'])
        comm = c/2/(float(k['contractSize'])*usd[s[:3]])*100 if k['commissionType'] == 'flat_USD' and c else c        # $5 a lot is read as the round trip, as in manual4.py
        out[s] = dict(side=spread(s, M[s][1])/2 + comm, swap=tuple(max(0., -float(k[x])*pt/p*100) for x in ('swapLong', 'swapShort')), raw=tuple(float(k[x])*pt/p*100*365 for x in ('swapLong', 'swapShort')))
    return out

class Mkt:
    def __init__(s, name, d, cost):
        s.name, s.group = name, M[name][1]; s.d = d; s.idx = d.index; s.o, s.h, s.l, s.c = (d[k].to_numpy(float) for k in ('open', 'high', 'low', 'close')); s.cost = cost; pc = np.r_[np.nan, s.c[:-1]]
        s.atr = pd.Series(np.nanmax([s.h - s.l, abs(s.h - pc), abs(s.l - pc)], axis=0)).rolling(20).mean().to_numpy(); s.days = (d.index - pd.Timestamp('1990-01-01')).days.to_numpy()
        s.memo = {}
    def legs(s, side):
        """Exposure buckets used for the correlation limit: both currencies of a pair, otherwise the group."""
        if s.group in ('fx', 'exotic'): return ((s.name[:3], side), (s.name[4:], -side))
        return ((s.group, side),)
    def outcome(s, i, side, k, how, maxb):
        """Signal on bar i -> (entry bar, exit bar, entry, stop, exit price, R after costs, cost in R, still open). The path after entry never feeds back into any signal."""
        key = (i, side, k, how, maxb)
        if key in s.memo: return s.memo[key]
        j = i + 1; n = len(s.c); r = k*s.atr[i]; e = s.o[j]; z = min(n, j + maxb)
        w, g, c, o = (s.l, s.h, s.c, s.o) if side > 0 else (-s.h, -s.l, -s.c, -s.o); E = side*e; base = E - r; stop = np.full(z - j, base); C = c[j:z]
        if how == 'trail': stop[1:] = np.maximum(base, np.maximum.accumulate(C)[:-1] - r)
        elif how.startswith('chan'):                              # close beyond the opposite channel, sold at the next open
            q = int(how[4:]); lo = pd.Series(w[max(0, j - q - 1):z]).shift().rolling(q).min().to_numpy()[-(z - j):]; leave = np.flatnonzero(C < lo)
        hit = np.flatnonzero(w[j:z] <= stop); a = int(hit[0]) if len(hit) else 10**9; b = z - j if z < n else 10**9
        if how.startswith('chan') and len(leave): b = min(b, int(leave[0]) + 1)
        if how.startswith('ma'):                                  # reversal exit: close back beyond the short average, filled at the next open; the stop stays fixed
            q = int(how[2:]); avg = pd.Series(c[max(0, j - q):z]).rolling(q).mean().to_numpy()[-(z - j):]; lv = np.flatnonzero(C > avg)
            if len(lv): b = min(b, int(lv[0]) + 1)
        op = False
        if a < b: x = j + a; px = stop[a] if a == 0 else min(o[x], stop[a])
        elif b < 10**9 and j + b < n: x = j + b; px = o[x]
        else: x = n - 1; px = c[x]; op = True                                              # open at the end of the data: marked at the last close
        px *= side; ct = ((abs(e) + abs(px))*s.cost['side'] + abs(e)*s.cost['swap'][0 if side > 0 else 1]*(s.days[x] - s.days[j]))/100
        v = s.memo[key] = (j, x, e, side*base, px, (side*(px - e) - ct)/r, ct/r, op); return v

def load(end=HOLD, start='2005-01-03', only=None, minbars=400):
    """Data strictly before `end`. The default hides the hold-out from every build run."""
    C = costs(); W = {}
    for s, c in C.items():
        if only and s not in only: continue
        d = raw(M[s][0]).loc[start:]; d = d[d.index < end] if end is not None else d
        if len(d) > minbars: W[s] = Mkt(s, d, c)
    return W

def portfolio(W, sig, k, how='trail', maxb=250, per_leg=2, week=4, frm='2006-01-01', to=None, hold=30, cap=.2):
    """sig(m) -> (side array in {-1,0,1}, score array), known at each bar's close. Trades whose expected cost (spread, commission and `hold` nights of swap)
    exceeds `cap` R are skipped. At most `per_leg` open trades share a currency (or group) in the same direction, and at most `week` entries a calendar week, best score first."""
    frm = pd.Timestamp(frm); to = pd.Timestamp(to) if to else pd.Timestamp.max; rows = []
    for m in W.values():
        sd, sc = sig(m); sd = np.nan_to_num(sd).astype(int); at = np.flatnonzero((sd != 0) & (m.atr > 0) & np.isfinite(sc))
        for i in at:
            if i + 1 >= len(m.c) or not frm <= m.idx[i + 1] <= to: continue
            s = sd[i]; exp = (2*m.cost['side'] + hold*m.cost['swap'][0 if s > 0 else 1])/100*m.c[i]/(k*m.atr[i])
            if exp <= cap: rows.append((m.idx[i], -sc[i], m.name, i, s))
    rows.sort(); live = []; T = []; cnt = {}
    for day, sc, name, i, s in rows:
        m = W[name]; live = [p for p in live if p[0] > day]                                # an exit during `day` is known at its close
        if any(p[1] == name for p in live): continue
        L = m.legs(s); used = [q for p in live for q in p[2]]
        if any(used.count(q) >= per_leg for q in L): continue
        nxt = m.idx[i + 1]; w = day.to_period('W-THU').ordinal                              # signals from Friday's close to Thursday's close fill Monday to Friday
        if cnt.get(w, 0) >= week: continue
        j, x, e, st, px, R, c, op = m.outcome(i, s, k, how, maxb); cnt[w] = cnt.get(w, 0) + 1
        live.append((m.idx[x] if not op else pd.Timestamp.max, name, L)); T.append((name, m.group, 'long' if s > 0 else 'short', m.idx[j], m.idx[x], e, st, px, R, c, op, i, len(live)))
    return pd.DataFrame(T, columns=['sym', 'group', 'side', 'entry_date', 'exit_date', 'entry', 'stop', 'exit', 'R', 'cost', 'open_at_end', 'bar', 'n_open'])

def baseline(W, t, k, how='trail', maxb=250, seeds=20, frm='2006-01-01', to=None):
    """Same markets, sides, counts, stop size and exit, but random entry days inside the same period."""
    frm = pd.Timestamp(frm); to = pd.Timestamp(to) if to else pd.Timestamp.max; out = []
    for z in range(seeds):
        g = np.random.default_rng(z); R = []
        for (n, s), q in t.groupby(['sym', 'side']):
            m = W[n]; ok = np.flatnonzero((m.atr > 0) & (m.idx >= frm) & (m.idx <= to)); ok = ok[ok < len(m.c) - 1]
            R += [m.outcome(int(i), 1 if s == 'long' else -1, k, how, maxb)[5] for i in g.choice(ok, len(q))]
        out.append(np.mean(R))
    return np.array(out)

def ci(t, n=2000):
    g = t.groupby(t.entry_date.dt.to_period('M')).R.agg(['sum', 'count']).to_numpy(); r = np.random.default_rng(0); x = g[r.integers(0, len(g), (n, len(g)))].sum(axis=1); return np.percentile(x[:, 0]/x[:, 1], [5, 95])

def stats(t, frm, to, mid):
    yrs = (pd.Timestamp(to) - pd.Timestamp(frm)).days/365.25; lo, hi = ci(t); a, b = t[t.entry_date < mid].R, t[t.entry_date >= mid].R
    return dict(trades=len(t), per_week=len(t)/yrs/52.18, min_year=int(t.groupby(t.entry_date.dt.year).size().min()), win=100*(t.R > 0).mean(), avgR=t.R.mean(), lo90=lo, hi90=hi, avgR_2x=(t.R - t.cost).mean(), half1=a.mean(), half2=b.mean(), cost=t.cost.mean(), days=(t.exit_date - t.entry_date).dt.days.mean(), max_open=int(t.n_open.max()))
