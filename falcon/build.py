"""Assemble the instrument books used by the backtest and by the scanner."""
import pandas as pd
from . import data, trend
from .engine import Book
from . import velotrade
from .strategies import features, rs_rank

STRATS = {'stock': ('trend', 'rsi2dip', 'kote'), 'metal': ('trend', 'kote'), 'index': ('trend', 'kote'), 'crypto': ('trend', 'kote')}

# Scanned daily. The other setups lost money or failed the team review on 2026-12-20 (reports/verdict.csv, knowledge/findings.md).
# STRATS above stays as it was so the old research can be rerun.
LIVE = {'stock': ('rsi2dip',), 'metal': ('trend',), 'crypto': ('trend',)}

def books(refresh=False, broad=False, failed=None, extra=False, dropped=None):
    """extra=True adds the 9 scan-only stocks; research runs leave it off so saved results stay comparable."""
    world, bad = data.extend(data.stooq(), refresh)
    if failed is not None: failed += bad
    raw_s, raw_w, raw_c = data.stocks(), world, data.crypto(refresh, failed)
    if extra:
        more, bad, gone = data.extra_stocks(raw_s['AAPL'].index, refresh); raw_s = {**raw_s, **more}
        if failed is not None: failed += bad
        if dropped is not None: dropped += gone
    closes = pd.DataFrame({t: d.close for t, d in raw_s.items()}); rs = rs_rank(closes)
    norm = closes.pct_change(fill_method=None).mean(axis=1).add(1).cumprod()        # equal-weight market proxy
    up = lambda s: (s > s.rolling(200).mean()).where(s.rolling(200).mean().notna())
    reg = {'stock': up(norm), 'crypto': up(raw_c['BTCUSD'].close), 'metal': up(raw_w['XAUUSD'].close), 'index': up(raw_w['US100'].close)}
    names = {t: t for t in raw_s} if broad else data.ftmo_stocks(raw_s)
    out = {s: Book(s, 'stock', features(raw_s[t], 'stock', rs[t], reg['stock'])) for s, t in names.items()}
    for s, d in raw_w.items():
        k = 'metal' if s in data.METALS else 'index'; out[s] = Book(s, k, features(d, k, None, reg[k]))
    for s, d in raw_c.items(): out[s] = Book(s, 'crypto', features(d, 'crypto', None, reg['crypto']))
    for b in out.values(): b.__init__(b.sym, b.cls, velotrade.add(b.f))
    return trend.mark(out, norm)
