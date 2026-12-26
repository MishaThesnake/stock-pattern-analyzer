# Falcon Peak: ideas from QuantConnect's public pages, on data that includes failed companies. Rules and pass marks: research/quantconnect/PROTOCOL.md
# Places no orders. It collects daily bars, then runs three tests at the end and writes the FP lines to the log.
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
        out.append((s, t0, (px - e - SIDE * (px + e) - NIGHT * e * (N[t] - N[t0])) / r))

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


def single(P, A, leave, k, hold, t, j):
    # one share bought at the open of t with the same exits
    O, L, C, N = P
    o, a = O[t, j], A[t - 1, j]
    if not o > 0 or not a > 0 or k * a >= 0.5 * o:
        return np.nan
    r = max(k * a, 0.005 * o)
    z, last, out = t, C[t, j], False
    for i in range(t, len(N)):
        if C[i, j] != C[i, j]:
            if N[i] - N[z] > 10:
                break
            continue
        if out:
            z, last = i, O[i, j]
            break
        if L[i, j] <= o - r:
            z, last = i, o - r if i == t else min(O[i, j], o - r)
            break
        z, last, out = i, C[i, j], i - t + 1 >= hold or bool(leave[i, j])
    return (last - o - SIDE * (last + o) - NIGHT * o * (N[z] - N[t])) / r


def judge(W, start, say, runs=200, hide=False):
    F = features(W)
    c, el, days = F["close"], F["elig"], F["close"].index
    a = int(days.searchsorted(pd.Timestamp(start)))
    P = [F[x].to_numpy(float) for x in ("open", "low", "close")] + [days.values.astype("datetime64[D]").astype(np.int64)]
    A, A14, X, weeks = F["atr"].to_numpy(float), F["atr14"].to_numpy(float), (c > F["ma5"]).to_numpy(bool), (days[-1] - days[a]).days / 7

    def signals(s):
        S = s.to_numpy(float).copy()
        S[:a] = np.nan
        return order(S)

    def line(name, t):
        z = pd.DataFrame(t, columns=["s", "a", "R"]).sort_values("a", kind="stable")
        z["date"] = days[z.a]
        g = z.groupby(z.date.dt.to_period("M")).R.agg(["sum", "count"]).to_numpy()
        b = g[np.random.default_rng(7).integers(0, len(g), (10000, len(g)))].sum(axis=1)
        lo = np.quantile(b[:, 0] / b[:, 1], [0.05 / 9, 0.05])
        parts = [z.R[(z.date >= u) & (z.date < v)] for u, v in (("1998", "2005"), ("2005", "2016"), ("2016", "2099"))]
        say(f"FP {name}: n {len(z)}, {len(z) / weeks:.2f}/wk, win {100 * (z.R > 0).mean():.0f}%, R {z.R.mean():+.3f} | " + " ".join(f"{p.mean():+.3f}({len(p)})" for p in parts) + f" | low {lo[0]:+.3f} {lo[1]:+.3f}")
        return z.R.mean()

    # B: RSI-2 with the stop working on the entry day
    up = el & (c > F["ma50"]) & (F["ma50"] > F["ma200"])
    q = signals(F["raw"].where(up & (F["rs"] >= 0.8) & (F["rsi2"] < 10)))
    line("RSI2", simulate(P, A14, q, X, 2.5, 10, 8, 8, 0.5))

    # D: WEAK
    good = (F["mok"] & ~(F["mrsi"] < 10)).to_numpy()
    pool = (el & (c > F["ma200"])).to_numpy(bool) & good[:, None]
    q = signals((-F["z"]).where((F["z"] < -1.5) & pd.DataFrame(pool, days, c.columns)))
    t = simulate(P, A, q, None, 2.5, 5, 3, 8)
    if hide:
        say(f"WEAK runs, {len(t) > 0}")
        runs = 2
    else:
        real = line("WEAK", t)
    rng, size = np.random.default_rng(7), [min(len(v), 8) for v in q.values()]
    ok, rnd = np.flatnonzero(pool.any(axis=1) & (np.arange(len(days)) >= a)), []
    for _ in range(runs):
        z = {}
        for d, m in zip(rng.choice(ok, min(len(size), len(ok)), replace=False), size):
            z[int(d)] = [int(j) for j in rng.permutation(np.flatnonzero(pool[d]))[:m]]
        rnd.append(np.mean([x[2] for x in simulate(P, A, z, None, 2.5, 5, 3, 8)]))
    if not hide:
        say(f"FP WEAK random {np.mean(rnd):+.3f}, beats {100 * np.mean(np.array(rnd) < real):.1f}% of {runs}")

    # A: neighbours of DOWN3 against every share of the same group on the same days
    dn, rows = c < c.shift(), []
    for k, hold in product((2.0, 2.5, 3.0), (7, 10, 13)):
        known = {}
        for n, rs in product((2, 3, 4), (0.6, 0.7, 0.8)):
            g = up & (F["rs"] >= rs)
            s = g.copy()
            for i in range(n):
                s &= dn.shift(i, fill_value=False)
            s &= F["mok"].to_numpy()[:, None]
            t = simulate(P, A, signals(F["raw"].where(s)), X, k, hold, 3, 8)
            G, same = g.to_numpy(bool), {}
            for d in {x[0] for x in t}:
                v = []
                for j in np.flatnonzero(G[d]):
                    if (d, j) not in known:
                        known[d, j] = single(P, A, X, k, hold, d + 1, j)
                    v.append(known[d, j])
                same[d] = np.nanmean(v)
            rows.append((n, rs, k, hold, len(t), np.mean([x[2] for x in t]), np.mean([same[x[0]] for x in t])))
    z = pd.DataFrame(rows, columns=["n", "rs", "k", "hold", "trades", "R", "same"])
    say(f"FP GRID {len(z)} cells: above 0R {100 * (z.R > 0).mean():.0f}%, beat same-day group {100 * (z.R > z['same']).mean():.0f}%, median R {z.R.median():+.3f}, median same-day {z['same'].median():+.3f}, worst {z.R.min():+.3f}, best {z.R.max():+.3f}")
    m = z[(z.n == 3) & (z.rs == 0.7) & (z.k == 2.5) & (z.hold == 10)].iloc[0]
    say(f"FP GRID middle: n {int(m.trades)}, R {m.R:+.3f}, same-day {m['same']:+.3f}")
    for k in ("n", "rs", "k", "hold"):
        say(f"FP GRID by {k}: " + ", ".join(f"{i:g}: {v.R.mean():+.3f} vs {v['same'].mean():+.3f}" for i, v in z.groupby(k)))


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
