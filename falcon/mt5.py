"""Writes the file that mt5/FalconPeak.mq5 draws. One row per scanned symbol: what the rules say and why. No orders, no login."""
import pathlib
import pandas as pd
from .build import LIVE
OUT = pathlib.Path(__file__).resolve().parent.parent/'mt5/levels/levels.tsv'
NAME = dict(trend='Trend breakout', rsi2dip='RSI-2 dip'); WIDTH = 60       # MT5 cuts label text at 63 characters

def checks(strat, f, cls, i=-1):
    """Each condition of a setup on row i as (text, passed). All passed = the same signal the backtest uses."""
    x = f.iloc[i]; n = len(f) + i if i < 0 else i; w = f.iloc[max(0, n-251):n+1]; p = lambda v: f'{v:,.2f}' if v >= 10 else f'{v:.5g}'; full = len(w) == 252
    if strat == 'rsi2dip':
        return [(f'Close above 50-day average {p(x.ma50)}', x.close > x.ma50), ('50-day above 200-day average', x.ma50 > x.ma200),
                (f'RSI-2 below 10 (now {x.rsi2:.0f})', x.rsi2 < 10), (f'Strength in top 20% (beats {100*x.rs:.0f}%)' if x.rs == x.rs else 'Strength rank unknown', x.rs >= .8)]
    hi20 = f.high.iloc[max(0, n-20):n].max() if n >= 20 else float('nan'); old = f.ma200.iloc[n-22] if n >= 22 else float('nan')
    out = [(f'Close above 50-day average {p(x.ma50)}', x.close > x.ma50), ('50-day above 150-day average', x.ma50 > x.ma150), ('150-day above 200-day average', x.ma150 > x.ma200),
           ('200-day average rising', x.ma200 > old), ('Within 25% of the 1-year high', full and x.close >= .75*w.high.max())]
    if cls == 'crypto': out.append(('30%+ above the 1-year low', full and x.close >= 1.3*w.low.min()))
    return out + [(f'Close above 20-day high {p(hi20)}', x.close > hi20)]

def write(books, rows, stale=(), con=None, path=OUT):
    """rows = today's scan rows. Open paper trades come from the journal. Columns: symbol, date, state, entry, stop, lines split by |."""
    today = {r['sym']: r for r in rows}; held = {}
    if con is not None:
        for s in con.execute("select * from signals where status in ('pending','open')").fetchall():
            if s['strat'] in LIVE.get(s['cls'], ()): held[s['sym']] = s
    L = []
    for sym, b in books.items():
        if b.cls not in LIVE: continue
        day = str(b.f.index[-1].date()); e = s = 0.
        if sym in stale: state, lines = 'OLD', ['Not scanned: the price data is too old']
        elif sym in today:
            r = today[sym]; e, s = r['plan_entry'], r['plan_stop']; state = 'SIGNAL'
            lines = [f"Grade {r['grade']}: {NAME[r['strat']]}", 'Entry: next open (line = last close)' if r['_m'] else 'Entry: buy limit at the line', f"Stop is {100*(1-s/e):.1f}% below entry"]
        elif sym in held:
            r = held[sym]; e, s = r['entry'] or r['plan_entry'], r['stop'] or r['plan_stop']; state = 'PAPER'
            lines = [f"Paper trade from {r['signal_date']}: {NAME[r['strat']]}", f"Grade {r['grade']}, {r['status']}"]
        else: state, lines = 'NONE', ['No trade']
        if state != 'OLD':
            for st in LIVE[b.cls]: lines += [f'{NAME[st]} rules:'] + [('[yes] ' if ok else '[NO]  ') + t for t, ok in checks(st, b.f, b.cls)]
        L.append('\t'.join([sym, day, state, f'{e:.8g}', f'{s:.8g}', '|'.join(x[:WIDTH] for x in lines)]))
    path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_suffix('.tmp'); tmp.write_text('\n'.join(L)+'\n', encoding='ascii', errors='replace', newline='\n'); tmp.replace(path); return len(L)
