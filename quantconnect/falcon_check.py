# Falcon Peak: independent check on QuantConnect's US stock data, which includes companies that failed or were bought. Backtest only.
# Pick ONE strategy, press Backtest, then read the FP numbers in the statistics bar above the chart.
#   "smooth" = smooth leaders     "dip" = market dip     "rsi2" = RSI-2 dip
from AlgorithmImports import *
import numpy as np
from collections import deque

STRATEGY = "smooth"
RSI2_MARKET_FILTER = False                    # our RSI-2 rule has none; True buys only while SPY is above its 200-day average
START, END = (2005, 1, 3), (2026, 3, 11)      # the same years as our own test
RISK = 0.01                                   # share of the account risked per trade
SIDE, NIGHT = 0.0007, 0.00022                 # our costs: each side, and each night
RULES = {"smooth": dict(slots=6, per=3, k=3.0, atr=20, hold=20), "dip": dict(slots=12, per=6, k=2.5, atr=20, hold=5), "rsi2": dict(slots=8, per=8, k=2.5, atr=14, hold=10)}


class CostModel(FeeModel):
    def get_order_fee(self, parameters):
        q, p = abs(parameters.order.quantity), parameters.security.price
        return OrderFee(CashAmount(float(q) * float(p) * SIDE, "USD"))


def rsi2(c):
    d = np.diff(c)
    up = dn = 0.0
    for i, x in enumerate(d):
        g, l = max(x, 0.0), max(-x, 0.0)
        up, dn = (g, l) if i == 0 else (0.5 * up + 0.5 * g, 0.5 * dn + 0.5 * l)
    return 100 - 100 / (1 + up / max(dn, 1e-12))


def atr(b, n):
    h, l, p = b[-n:, 1], b[-n:, 2], b[-n - 1:-1, 3]
    return float(np.mean(np.maximum(h - l, np.maximum(abs(h - p), abs(l - p)))))


def strength(c):
    r = lambda n: c[-1] / c[-1 - n] - 1
    return 0.4 * r(63) + 0.2 * r(126) + 0.2 * r(189) + 0.2 * r(252)


def smoothness(c):
    r = np.diff(c[-127:]) / c[-127:-1]
    return (c[-1] / c[-127] - 1) / max(np.std(r, ddof=1) * np.sqrt(126), 1e-9)


class FalconPeakCheck(QCAlgorithm):
    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(1000000)
        self.p = RULES[STRATEGY]
        self.bars, self.trades, self.pending, self.done = {}, {}, {}, []
        self.value, self.seen, self.members, self.pool, self.month, self.week = {}, {}, set(), [], None, None
        self.universe_settings.resolution = Resolution.DAILY
        self.universe_settings.data_normalization_mode = DataNormalizationMode.ADJUSTED
        self.universe_settings.leverage = 10
        self.set_security_initializer(self.prepare)
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.add_universe(self.choose)
        self.set_warm_up(timedelta(days=420))

    def prepare(self, security):
        security.set_fee_model(CostModel())
        security.set_leverage(10)

    # ---------- the 50 most traded companies, chosen again each month from their one-year average ----------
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
        self.pool = ranked[:300] if STRATEGY == "rsi2" else ranked[:50]      # RSI-2 ranks strength in a wider group
        return self.pool

    def on_securities_changed(self, changes):
        for x in changes.added_securities:
            if x.symbol not in self.bars:
                q = deque(maxlen=260)
                for b in self.history[TradeBar](x.symbol, 260, Resolution.DAILY):
                    q.append((float(b.open), float(b.high), float(b.low), float(b.close), b.end_time))
                self.bars[x.symbol] = q
        for x in changes.removed_securities:
            if x.symbol not in self.trades and x.symbol not in self.pending and x.symbol != self.spy:
                self.bars.pop(x.symbol, None)

    # ---------- once a day, after the close ----------
    def on_data(self, data):
        fresh = set()
        for s in list(self.bars):
            b = data.bars.get(s) if data.bars.contains_key(s) else None
            if b is None:
                continue
            q = self.bars[s]
            if not q or b.end_time > q[-1][4]:
                q.append((float(b.open), float(b.high), float(b.low), float(b.close), b.end_time))
            fresh.add(s)
        if self.spy not in fresh or self.is_warming_up:
            return
        for s, x in list(self.pending.items()):          # a limit order that did not fill today is dropped
            if s not in self.trades or self.trades[s]["leave"]:
                if x["ticket"] is not None:
                    x["ticket"].cancel()
            self.pending.pop(s, None)
        for s, t in list(self.trades.items()):
            if s not in fresh or t["leave"]:
                continue
            t["bars"] += 1
            c = self.table(s)[:, 3]
            if t["bars"] >= self.p["hold"] or STRATEGY == "rsi2" and c[-1] > c[-5:].mean():
                t["leave"] = True
                if t["stop"] is not None:
                    t["stop"].cancel()
                self.market_on_open_order(s, -t["qty"], tag="exit")
        self.enter(fresh)

    def table(self, s):
        return np.array([x[:4] for x in self.bars[s]], dtype=float)

    def enter(self, fresh):
        m = self.table(self.spy)[:, 3]
        wk = self.time.isocalendar()[:2]
        new_week = wk != self.week
        gate = STRATEGY != "rsi2" or RSI2_MARKET_FILTER
        if len(m) < 200 or gate and m[-1] <= m[-200:].mean():
            if STRATEGY == "smooth" or STRATEGY == "dip" and rsi2(m) < 10:
                self.week = wk
            return
        if STRATEGY == "smooth":
            self.week = wk
            if not new_week:
                return
        if STRATEGY == "dip":
            if not new_week or rsi2(m) >= 10:
                return
            self.week = wk
        T = {s: self.table(s) for s in self.pool if s in fresh and s in self.bars and len(self.bars[s]) >= 254}
        raw = {s: strength(b[:, 3]) for s, b in T.items()}
        if STRATEGY == "smooth":
            score = {s: smoothness(T[s][:, 3]) for s in T if s in self.members}
            score = {s: v for s, v in score.items() if v > 0}
        elif STRATEGY == "dip":
            score = {s: raw[s] for s in T if s in self.members}
        else:
            cut = np.quantile(list(raw.values()), 0.8) if raw else 0
            score = {}
            for s in T:
                c = T[s][:, 3]
                m50 = c[-50:].mean()
                if s in self.members and raw[s] >= cut and c[-1] > m50 > c[-200:].mean() and rsi2(c) < 10:
                    score[s] = raw[s]
        best = sorted(score, key=lambda s: -score[s])
        if STRATEGY == "smooth":
            best = best[:self.p["per"]]
        used, new = sum(not t["leave"] for t in self.trades.values()), 0
        for s in best:
            if used >= self.p["slots"] or new >= self.p["per"]:
                break
            if s in self.trades and not self.trades[s]["leave"]:
                continue
            a, c = atr(T[s], self.p["atr"]), T[s][-1, 3]
            risk = self.p["k"] * a
            if not 0 < risk < 0.5 * c:
                continue
            qty = int(RISK * float(self.portfolio.total_portfolio_value) / risk)
            if qty < 1:
                continue
            self.pending[s] = dict(risk=risk, ticket=None)
            if STRATEGY == "rsi2":
                self.pending[s]["ticket"] = self.limit_order(s, qty, round(c - 0.5 * a, 2), tag="entry")
            else:
                self.market_on_open_order(s, qty, tag="entry")
            used += 1
            new += 1

    # ---------- fills ----------
    def on_order_event(self, e):
        if e.status != OrderStatus.FILLED:
            return
        s, px = e.symbol, float(e.fill_price)
        if e.fill_quantity > 0:
            x = self.pending.pop(s, None)
            if x is None:
                return
            q = int(e.fill_quantity)
            self.trades[s] = dict(entry=px, risk=x["risk"], qty=q, bars=0, leave=False, day=self.time, stop=self.stop_market_order(s, -q, round(px - x["risk"], 2), tag="stop"))
        elif s in self.trades:          # our sale, the stop, or the last price of a company that left the market
            t = self.trades.pop(s)
            if t["stop"] is not None and t["stop"].status not in (OrderStatus.FILLED, OrderStatus.CANCELED):
                t["stop"].cancel()
            nights = (self.time - t["day"]).days
            r = (px - t["entry"] - SIDE * (px + t["entry"]) - NIGHT * t["entry"] * nights) / t["risk"]
            self.done.append((t["day"].year, r))

    def on_end_of_algorithm(self):
        r = np.array([x[1] for x in self.done])
        if not len(r):
            self.log("FP: no trades")
            return
        years = sorted({x[0] for x in self.done})
        by = {y: np.mean([x[1] for x in self.done if x[0] == y]) for y in years}
        self.set_runtime_statistic("FP trades", str(len(r)))
        self.set_runtime_statistic("FP win", f"{100 * (r > 0).mean():.1f}%")
        self.set_runtime_statistic("FP avg R", f"{r.mean():+.3f}")
        self.set_runtime_statistic("FP years up", f"{sum(v > 0 for v in by.values())}/{len(by)}")
        self.log(f"FP {STRATEGY}: {len(r)} trades, {100 * (r > 0).mean():.1f}% wins, {r.mean():+.3f}R, spread of R {r.std(ddof=1):.2f}")
        self.log("FP by year: " + ", ".join(f"{y} {v:+.2f}" for y, v in by.items()))
