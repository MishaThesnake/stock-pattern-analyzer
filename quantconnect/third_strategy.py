# Falcon Peak: search for a third strategy on data that includes failed companies. Rules and pass marks: PROTOCOL_third_strategy.md
# Places no orders. It collects daily bars, then tests every rule at the end and writes the FP lines to the log.
from AlgorithmImports import *
import numpy as np, pandas as pd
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
    return F


def rules(F):
    # name -> (score where there is a signal, exit-at-next-open table or None, settings)
    c, o, h, l, el, rs, raw = (F[k] for k in ("close", "open", "high", "low", "elig", "rs", "raw"))
    days = c.index
    week = pd.Series(days.to_period("W"), days)
    first = ~week.duplicated()
    low = F["mrsi"] < 10
    wk = pd.Series((days + pd.Timedelta(days=1)).to_period("W-SUN"), days)
    dip = low & ~wk.where(low).duplicated()
    left = pd.Series([np.busday_count(d.date(), (d + pd.offsets.MonthEnd(0)).date() + pd.Timedelta(days=1)) - 1 for d in days], days)
    month = pd.Series(days.to_period("M"), days)
    turn = left <= 4
    turn &= ~month.where(turn).duplicated()
    on = lambda when: el.mul(when, axis=0).astype(bool)
    trend = (c > F["ma50"]) & (F["ma50"] > F["ma200"]) & (rs >= 0.7)
    top = lambda s: s.where(s.rank(axis=1, ascending=False) <= 3)
    out = dict(
        DIP=(raw.where(on(dip)), None, dict(k=2.5, hold=5, per=6, slots=12)),
        BRK=(raw.where(el & (rs >= 0.7) & (c > c.shift().rolling(20).max())), c < F["ma50"], dict(k=3, hold=10**6, per=3, slots=8)),
        GAP=(raw.where(el & (o >= 1.05 * c.shift()) & (c >= o) & (F["vx"] >= 2)), None, dict(k=3, hold=60, per=3, slots=8)),
        MOM=(top((c.shift(21) / c.shift(252)).where(on(first))), None, dict(k=3, hold=20, per=3, slots=6)),
        HI52=(top((c / h.rolling(252, min_periods=227).max()).where(on(first))), None, dict(k=3, hold=20, per=3, slots=6)),
        LOSE=(top((-c.pct_change(5, fill_method=None)).where(on(first) & (c > F["ma200"]))), None, dict(k=2.5, hold=5, per=3, slots=6)),
        TOM=(top(raw.where(on(turn))), None, dict(k=2.5, hold=7, per=3, slots=6)),
        IBS=(raw.where(el & trend & (c - l <= 0.1 * (h - l)) & (h > l)), c > h.shift(), dict(k=2.5, hold=10, per=3, slots=8)),
        DOWN3=(raw.where(el & trend & (c < c.shift()) & (c.shift() < c.shift(2)) & (c.shift(2) < c.shift(3))), c > F["ma5"], dict(k=2.5, hold=10, per=3, slots=8)))
    return {n: (s.where(on(F["mok"])), x, kw) for n, (s, x, kw) in out.items()}


def simulate(P, score, leave, k, hold, per, slots):
    # signal at the close of t-1, fill at the open of t; a place or a name freed after the open is not free that morning
    O, L, C, A, day = P
    held, out = {}, []

    def close(j, t, px):
        e, r, _, t0 = held.pop(j)[:4]
        out.append((t0, t, (px - e - SIDE * (px + e) - NIGHT * e * (day[t] - day[t0])) / r))

    for t in range(1, len(day)):
        late, gone = 0, set()
        for j in list(held):
            q = held[j]
            c = C[t, j]
            if c != c:
                if day[t] - day[q[6]] > 10 or t == len(day) - 1:
                    close(j, t, q[7])
                continue
            if q[5]:
                close(j, t, O[t, j])
            elif L[t, j] <= q[2]:
                if O[t, j] > q[2]:
                    late += 1
                    gone.add(j)
                close(j, t, min(O[t, j], q[2]))
            else:
                q[4] += 1
                q[6], q[7] = t, c
                q[5] = q[4] >= hold or leave is not None and bool(leave[t, j])
                if t == len(day) - 1:
                    close(j, t, c)
        new = 0
        for j in score.get(t - 1, ()):
            if new >= per or len(held) + late >= slots:
                break
            o, a = O[t, j], A[t - 1, j]
            if j in held or j in gone or not o > 0 or not a > 0 or k * a >= 0.5 * o:
                continue
            new += 1
            r = max(k * a, 0.005 * o)
            held[j] = [o, r, o - r, t, 1, hold <= 1 or leave is not None and bool(leave[t, j]), t, C[t, j]]
            if L[t, j] <= o - r:
                close(j, t, o - r)
                late += 1
    return out


def order(S):
    # {day number: names, best score first}
    d = {}
    for t in np.flatnonzero(np.isfinite(S).any(axis=1)):
        d[int(t)] = [int(j) for j in np.argsort(-S[t], kind="stable")[: int(np.isfinite(S[t]).sum())]]
    return d


def judge(W, start, say, runs=20, seed=7):
    F = features(W)
    days = F["close"].index
    a = int(days.searchsorted(pd.Timestamp(start)))
    P = [F[x].to_numpy(float) for x in ("open", "low", "close", "atr")] + [days.values.astype("datetime64[D]").astype(np.int64)]
    E, up, rng, res = F["elig"].to_numpy(bool), np.flatnonzero(F["mok"].to_numpy(bool)), np.random.default_rng(seed), {}
    up = up[(up >= a) & (E[up].sum(axis=1) >= 20)]
    for n, (s, x, kw) in rules(F).items():
        S = s.to_numpy(float).copy()
        S[:a] = np.nan
        q, X = order(S), None if x is None else x.to_numpy(bool)
        t = pd.DataFrame(simulate(P, q, X, **kw), columns=["a", "z", "R"])
        if len(t) < 30:
            say(f"FP {n}: only {len(t)} trades")
            continue
        t["date"] = days[t.a]
        t = t.sort_values("a", kind="stable")
        res[n] = t
        parts = [t.R[(t.date >= u) & (t.date < v)] for u, v in (("1998", "2005"), ("2005", "2016"), ("2016", "2099"))]
        g = t.groupby(t.date.dt.to_period("M")).R.agg(["sum", "count"]).to_numpy()
        b = g[rng.integers(0, len(g), (4000, len(g)))].sum(axis=1)
        lo = np.quantile(b[:, 0] / b[:, 1], [0.05 / 8, 0.05])
        size, rnd = [min(len(v), 12) for v in q.values()], []
        for _ in range(runs):
            z = {}
            for d, m in zip(rng.choice(up, min(len(size), len(up)), replace=False), size):
                z[int(d)] = [int(j) for j in rng.permutation(np.flatnonzero(E[d]))[:m]]
            v = simulate(P, z, X, **kw)
            rnd.append(np.mean([y[2] for y in v]) if v else 0)
        ok = all(len(p) > 0 and p.mean() > 0 for p in parts) and np.mean(np.array(rnd) < t.R.mean()) >= 0.9
        say(f"FP {n}: n {len(t)}, {len(t) / ((days[-1] - days[a]).days / 7):.2f}/wk, win {100 * (t.R > 0).mean():.0f}%, R {t.R.mean():+.3f} | "
            + " ".join(f"{p.mean():+.3f}({len(p)})" for p in parts) + f" | low {lo[0]:+.3f} {lo[1]:+.3f} | random {np.mean(rnd):+.3f}, beats {100 * np.mean(np.array(rnd) < t.R.mean()):.0f}% | "
            + ("PASS" if ok and lo[0] > 0 else "PAPER TEST" if ok and lo[1] > 0 else "no"))
    if "DIP" in res:
        w = {n: set(t.date.dt.to_period("W")) for n, t in res.items()}
        say("FP share of its weeks without a DIP trade: " + ", ".join(f"{n} {100 * len(w[n] - w['DIP']) / len(w[n]):.0f}%" for n in w if n != "DIP"))
    return res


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
