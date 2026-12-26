# Falcon Peak: eight swing rules found on QuantConnect, on data that includes failed companies. Rules and pass marks: research/quantconnect/PROTOCOL_new_rules.md
# Places no orders. It collects daily bars, then tests every rule at the end and writes the FP lines to the log.
from AlgorithmImports import *
import numpy as np, pandas as pd
from itertools import product
SIDE, NIGHT = 0.0007, 0.00022


def features(W):
    c, h, l = W["close"], W["high"], W["low"]
    p, F = c.shift(), dict(W)
    F["atr"] = np.maximum(h - l, np.maximum((h - p).abs(), (l - p).abs())).rolling(20, min_periods=15).mean()
    for n in (5, 50, 200):
        F[f"ma{n}"] = c.rolling(n, min_periods=int(n * 0.9)).mean()
    r = lambda n: c.pct_change(n, fill_method=None)
    F["raw"] = 0.4 * r(63) + 0.2 * r(126) + 0.2 * r(189) + 0.2 * r(252)
    F["rs"] = F["raw"].where(W["elig"]).rank(axis=1, pct=True)
    F["vx"] = W["volume"] / W["volume"].shift().rolling(50, min_periods=30).mean()
    m = W["mkt"]
    d = m.diff()
    up, dn = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    F["mrsi"], F["mok"] = 100 - 100 / (1 + up / dn.replace(0, 1e-12)), m > m.rolling(200).mean()
    F["atr14"] = np.maximum(h - l, np.maximum((h - p).abs(), (l - p).abs())).rolling(14).mean()
    d = c.diff()
    up, dn = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    F["rsi2"] = 100 - 100 / (1 + up / dn.replace(0, 1e-12))
    x = c.pct_change(fill_method=None)
    x = x.sub(x.where(W["elig"]).mean(axis=1), axis=0)
    F["z"] = x.rolling(5).sum() / (x.rolling(60).std() * 5 ** 0.5)
    return F


def order(S):
    d = {}
    for t in np.flatnonzero(np.isfinite(S).any(axis=1)):
        d[int(t)] = [int(j) for j in np.argsort(-S[t], kind="stable")[: int(np.isfinite(S[t]).sum())]]
    return d


def simulate(P, A, score, leave, k, hold, per, slots, lim=None):
    # signal at the close of t-1, bought at the open of t (or at a limit lim x ATR under the close, that day only); the stop works from day one
    O, L, C, N = P
    held, out = {}, []

    def close(j, t, px):
        e, r, _, t0, s = held.pop(j)[:5]
        out.append((s, t0, (px - e - SIDE * (px + e) - NIGHT * e * (N[t] - N[t0])) / r, 0.0025 * e / r))

    for t in range(1, len(N)):
        late, gone = 0, set()
        for j in list(held):
            q = held[j]
            if C[t, j] != C[t, j]:
                if N[t] - N[q[7]] > 10 or t == len(N) - 1:
                    close(j, t, q[8])
                continue
            if q[6]:
                close(j, t, O[t, j])
            elif L[t, j] <= q[2]:
                if O[t, j] > q[2]:
                    late += 1
                    gone.add(j)
                close(j, t, min(O[t, j], q[2]))
            else:
                q[5] += 1
                q[7], q[8] = t, C[t, j]
                q[6] = q[5] >= hold or leave is not None and bool(leave[t, j])
                if t == len(N) - 1:
                    close(j, t, C[t, j])
        new = 0
        for j in score.get(t - 1, ()):
            if new >= per or len(held) + late >= slots:
                break
            o, a = O[t, j], A[t - 1, j]
            if j in held or j in gone or not o > 0 or not a > 0 or k * a >= 0.5 * o:
                continue
            if lim is not None:
                b = C[t - 1, j] - lim * a
                if L[t, j] > b:
                    continue
                o = min(o, b)
            new += 1
            r = max(k * a, 0.005 * o)
            held[j] = [o, r, o - r, t, t - 1, 1, hold <= 1 or leave is not None and bool(leave[t, j]), t, C[t, j]]
            if L[t, j] <= o - r:
                close(j, t, o - r)
                late += 1
    return out


def rsi(c, n):
    d = c.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, 1e-12))


def slope_score(c, n=90):
    # yearly growth of the exponential regression line over n days, times R2
    x = np.arange(n) - (n - 1) / 2
    sx = (x ** 2).sum()
    Y = np.log(c.to_numpy(float))
    out = np.full(Y.shape, np.nan)
    for t in range(n - 1, len(Y)):
        y = Y[t - n + 1: t + 1]
        y = y - y.mean(axis=0)
        b = x @ y / sx
        out[t] = (np.exp(b * 252) - 1) * b * b * sx / np.maximum((y ** 2).sum(axis=0), 1e-12)
    return pd.DataFrame(out, c.index, c.columns)


def new_rules(F):
    # name -> (score, exit table or None, ATR name, settings, trend group for the random accounts)
    c, h, l, el, rs, raw = (F[k] for k in ("close", "high", "low", "elig", "rs", "raw"))
    days, m, day = c.index, F["mkt"], F["mok"]
    on = lambda s, when=day: s & pd.DataFrame(np.repeat(when.to_numpy(bool)[:, None], c.shape[1], 1), days, c.columns)
    place = (c - l) / (h - l).where(h > l)
    sma = lambda n: c.rolling(n, min_periods=int(n * 0.9)).mean()
    mid, sd = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    up200, up21 = c > F["ma200"], c > sma(21)
    week = pd.Series(days.to_period("W"), days)
    end = ~week.duplicated(keep="last")
    end.iloc[-1] = False
    wc = c[end.to_numpy()]
    wr = rsi(wc.ffill(limit=2), 2).where(wc.notna()).reindex(days)
    vol = c.pct_change(fill_method=None).rolling(100, min_periods=90).std()
    width = 4 * sd / mid
    r3 = rsi(c, 3)
    gap = (F["open"] / c.shift() - 1).abs().rolling(90, min_periods=80).max()
    wed = pd.Series(days.weekday == 2, days)
    lo5, hi5 = l.rolling(5).min(), h.rolling(5).max()
    sl = slope_score(c).where(on(el & (c > sma(100)) & (gap < 0.15), wed & day))
    out = dict(
        BAND=(raw.where(on(el & up200 & (c < h.rolling(10).max() - 2.5 * (h - l).rolling(25).mean()) & (place < 0.3))), (c > h.shift()) | ~up200, "atr", dict(k=2.5, hold=10, per=3, slots=8), up200),
        LOW10=(raw.where(on(el & ((place < 0.1) | (c <= c.rolling(10).min())) & (c > c.shift(252)))), None, "atr14", dict(k=2, hold=10, per=3, slots=8), up200),
        BOLL=(((mid - c) / sd).where(on(el & up200 & (c < mid - 2 * sd) & (rsi(c, 14) < 30) & (c <= 0.97 * c.rolling(60).max()))), (c >= mid) | ~up200, "atr", dict(k=2.5, hold=20, per=3, slots=10), up200),
        WKRSI=((-vol).where(on(el & (wr < 20), m > m.shift(126))), wr > 80, "pct", dict(k=0.1, hold=60, per=10, slots=10), up200),
        SQZ=(raw.where(on(el & (c > mid + 2 * sd) & (width.shift().rolling(100, min_periods=90).rank(pct=True) <= 0.3) & (F["ma50"] > F["ma200"]))), c < F["ma50"], "atr", dict(k=3, hold=10 ** 6, per=3, slots=8), up200),
        CLEN=(sl.where(sl.rank(axis=1, ascending=False) <= 3), c < sma(100), "atr", dict(k=3, hold=60, per=3, slots=8), up200),
        STOCH=(raw.where(on(el & up200 & (rs >= 0.85) & (c - lo5 <= 0.3 * (hi5 - lo5)))), ~(rs >= 0.85), "atr", dict(k=2.5, hold=20, per=3, slots=8), up200),
        CONT=(raw.where(on(el & up21 & (r3 > 70) & (r3.shift() > 70))), ~up21 & (r3 < 30) & (r3.shift() < 30), "atr", dict(k=3, hold=60, per=3, slots=8), up21))
    return out


def judge(W, start, say, runs=200, hide=False):
    F = features(W)
    c, el, days = F["close"], F["elig"], F["close"].index
    F["pct"] = c
    a = int(days.searchsorted(pd.Timestamp(start)))
    P = [F[x].to_numpy(float) for x in ("open", "low", "close")] + [days.values.astype("datetime64[D]").astype(np.int64)]
    weeks, wk = (days[-1] - days[a]).days / 7, days.to_period("W")

    def signals(s):
        S = s.to_numpy(float).copy()
        S[:a] = np.nan
        return order(S)

    # our three dips, only to see which weeks they leave empty
    up = el & (c > F["ma50"]) & (F["ma50"] > F["ma200"])
    X, busy = (c > F["ma5"]).to_numpy(bool), set()
    q = signals(F["raw"].where(up & (F["rs"] >= 0.8) & (F["rsi2"] < 10)))
    busy |= {wk[x[1]] for x in simulate(P, F["atr14"].to_numpy(float), q, X, 2.5, 10, 8, 8, 0.5)}
    dn, mk = c < c.shift(), F["mok"].to_numpy()[:, None]
    q = signals(F["raw"].where(up & (F["rs"] >= 0.7) & dn & dn.shift(1, fill_value=False) & dn.shift(2, fill_value=False) & mk))
    busy |= {wk[x[1]] for x in simulate(P, F["atr"].to_numpy(float), q, X, 2.5, 10, 3, 8)}
    low = F["mrsi"] < 10
    wn = pd.Series((days + pd.Timedelta(days=1)).to_period("W-SUN"), days)
    q = signals(F["raw"].where(el & (low & ~wn.where(low).duplicated() & F["mok"]).to_numpy()[:, None]))
    busy |= {wk[x[1]] for x in simulate(P, F["atr"].to_numpy(float), q, None, 2.5, 5, 6, 12)}

    for name, (s, leave, an, kw, trend) in new_rules(F).items():
        A, L = F[an].to_numpy(float), None if leave is None else leave.to_numpy(bool)
        q = signals(s)
        t = simulate(P, A, q, L, **kw)
        z = pd.DataFrame(t, columns=["s", "a", "R", "cost"]).sort_values("a", kind="stable")
        if len(z) < 30:
            say(f"FP {name}: only {len(z)} trades")
            continue
        z["date"] = days[z.a]
        g = z.groupby(z.date.dt.to_period("M")).R.agg(["sum", "count"]).to_numpy()
        rng = np.random.default_rng(7)
        b = g[rng.integers(0, len(g), (10000, len(g)))].sum(axis=1)
        lo = np.quantile(b[:, 0] / b[:, 1], [0.05 / 17, 0.05])
        parts = [z.R[(z.date >= u) & (z.date < v)] for u, v in (("1998", "2005"), ("2005", "2016"), ("2016", "2099"))]
        pool = (el & trend).to_numpy(bool) & F["mok"].to_numpy(bool)[:, None]
        ok = np.flatnonzero(pool.any(axis=1) & (np.arange(len(days)) >= a))
        size, rnd = [min(len(v), 10) for v in q.values()], []
        for _ in range(2 if hide else runs):
            y = {}
            for d, m in zip(rng.choice(ok, min(len(size), len(ok)), replace=False), size):
                y[int(d)] = [int(j) for j in rng.permutation(np.flatnonzero(pool[d]))[:m]]
            rnd.append(np.mean([x[2] for x in simulate(P, A, y, L, **kw)]))
        if hide:
            say(f"{name}: runs, {len(z)} trades, {len(z) / weeks:.2f}/wk")
            continue
        beat = np.mean(np.array(rnd) < z.R.mean())
        good = all(len(p) > 0 and p.mean() > 0 for p in parts) and beat >= 0.9
        w = {wk[x] for x in z.a}
        say(f"FP {name}: n {len(z)}, {len(z) / weeks:.2f}/wk, win {100 * (z.R > 0).mean():.0f}%, R {z.R.mean():+.3f} | " + " ".join(f"{p.mean():+.3f}({len(p)})" for p in parts)
            + f" | low {lo[0]:+.3f} {lo[1]:+.3f} | random {np.mean(rnd):+.3f}, beats {100 * beat:.0f}% | 0.25% worse {z.R.mean() - z.cost.mean():+.3f} | new weeks {100 * len(w - busy) / len(w):.0f}% | "
            + ("PASS" if good and lo[0] > 0 else "PAPER TEST" if good and lo[1] > 0 else "no"))


class FalconPeakSearch(QCAlgorithm):
    def initialize(self):
        self.set_start_date(1999, 3, 1)
        self.set_end_date(2026, 3, 11)
        self.set_cash(1000000)
        self.bars, self.part, self.elig, self.value, self.seen, self.last = {}, {}, {}, {}, {}, {}
        self.members, self.pool, self.month = set(), [], None
        self.universe_settings.resolution = Resolution.DAILY
        self.universe_settings.data_normalization_mode = DataNormalizationMode.ADJUSTED
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.add_universe(self.choose)
        self.set_warm_up(timedelta(days=420))

    def choose(self, fundamental):
        price = {}
        for f in fundamental:
            if not f.has_fundamental_data or f.price <= 0:
                continue
            s, v = f.symbol, float(f.dollar_volume)
            n = self.seen.get(s, 0) + 1
            self.seen[s] = n
            old = self.value.get(s, v)
            self.value[s] = old + (v - old) / min(n, 250)
            price[s] = float(f.price)
        if self.time.month == self.month and self.pool:
            return self.pool
        ranked = sorted((s for s in price if self.seen[s] >= 200 and price[s] > 5), key=lambda s: -self.value[s])
        if len(ranked) < 50:
            return Universe.UNCHANGED
        self.month = self.time.month
        self.members = set(ranked[:50])
        for s in self.members:
            self.last[s] = self.time
        self.pool = [s for s, t in self.last.items() if (self.time - t).days <= 365]      # former members stay a year, so open trades can finish
        return self.pool

    def add(self, s, b):
        k = (s, self.part.get(s, 0))
        q = self.bars.setdefault(k, {})
        d = b.time.date()          # the trading day itself
        if d not in q:
            q[d] = (float(b.open), float(b.high), float(b.low), float(b.close), float(b.volume))

    def on_securities_changed(self, changes):
        for x in changes.added_securities:
            s = x.symbol
            h = list(self.history[TradeBar](s, 260, Resolution.DAILY))
            q = self.bars.get((s, self.part.get(s, 0)))
            if q and h and max(q) < h[0].time.date():          # too long away: start a new series, never bridge a hole
                self.part[s] = self.part.get(s, 0) + 1
            for b in h:
                self.add(s, b)

    def on_data(self, data):
        if not data.bars.contains_key(self.spy):
            return
        d = data.bars[self.spy].time.date()
        for s in [self.spy] + self.pool:
            if data.bars.contains_key(s):
                self.add(s, data.bars[s])
        self.elig[d] = [(s, self.part.get(s, 0)) for s in self.members]

    def on_end_of_algorithm(self):
        spy = self.bars.pop((self.spy, 0))
        days = pd.DatetimeIndex(sorted(pd.Timestamp(d) for d in spy))
        keys = [k for k in self.bars if self.bars[k]]
        W = {}
        for i, n in enumerate(("open", "high", "low", "close", "volume")):
            W[n] = pd.DataFrame({j: pd.Series({pd.Timestamp(d): v[i] for d, v in self.bars[k].items()}) for j, k in enumerate(keys)}).reindex(days)
        at, E = {k: j for j, k in enumerate(keys)}, np.zeros(W["close"].shape, bool)
        for t, d in enumerate(days):
            for k in self.elig.get(d.date(), ()):
                if k in at:
                    E[t, at[k]] = True
        W["elig"] = pd.DataFrame(E, days, W["close"].columns) & W["close"].notna()
        W["mkt"] = pd.Series({pd.Timestamp(d): v[3] for d, v in spy.items()}).reindex(days)
        dead = sum(1 for k in keys if (days[-1].date() - max(self.bars[k])).days > 400)
        self.log(f"FP data: {len(days)} days from {days[0].date()}, {len(keys)} series, {dead} end over a year before the last day, members a day {E[E.any(axis=1)].sum(axis=1).mean():.0f}")
        judge(W, "1999-03-01", self.log)
