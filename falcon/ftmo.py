"""FTMO 2-Step simulator: +10% then +5%; fail at 10% total loss or 5% loss in a day (both % of the initial balance).
Simplifications: worst case assumes every position hits its daily low together; the 4-trading-day minimum is not modelled."""
import bisect, pandas as pd
from .engine import run

def phase(books, sig, dates, start, end, target, **kw):
    def halt(eq, low, day0):
        if low <= .90: return 'max loss'
        if low <= day0 - .05: return 'daily loss'
        if eq >= 1 + target: return 'pass'
    c, _ = run(books, sig, start, end, halt=halt, dates=dates[bisect.bisect_left(dates, start):], **kw)
    return c.attrs['result'] or 'open', c.index[-1]

def challenge(books, sig, dates, start, days=365, **kw):
    """(result, days taken, days taken by phase 1 if passed)"""
    end = start + pd.Timedelta(days=days); r, d = phase(books, sig, dates, start, end, .10, **kw); p1 = (d - start).days
    if r != 'pass': return r, p1, None
    if d >= end - pd.Timedelta(days=3): return 'open', p1, p1
    r, d = phase(books, sig, dates, d + pd.Timedelta(days=1), end, .05, **kw); return r, (d - start).days, p1
